#!/usr/bin/env python3
"""Combinado C · ClearVoice → perfil adaptativo → Sala Plus → Timbre C."""
import argparse
import math
import os
from pathlib import Path
import tempfile

os.environ.setdefault('HF_HUB_OFFLINE', '1')
os.environ.setdefault('MPLBACKEND', 'Agg')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
os.environ.setdefault('VECLIB_MAXIMUM_THREADS', '1')

import numpy as np
from scipy.signal import resample_poly
import soundfile as sf

import master
from restoration.engines import engine, WEIGHTS

LAB = Path(__file__).resolve().parent.parent / 'Podcast' / 'Lab'
PRE_LEVEL = -18.6  # mono input loudness of the one-minute Adobe reference


def convert(data, src, dst):
    if src == dst:
        return data
    div = math.gcd(src, dst)
    return resample_poly(data, dst // div, src // div)


def render(source, output, process, name):
    """Bound memory use, preserve the clock, and join chunks inside the overlap."""
    rate = process.rate
    with sf.SoundFile(source) as file, sf.SoundFile(
            output, 'x', samplerate=rate, channels=1, subtype='FLOAT') as writer:
        src = file.samplerate
        length = (len(file) * rate + src // 2) // src
        if not length:
            raise ValueError('Empty input')
        previous, carry = 0, None
        step = 8 * rate
        for start in range(0, length, step):
            left = max(0, start - rate)
            right = min(length, start + step + rate)
            file.seek(left * src // rate)
            count = (right - left) * src // rate if right < length else -1
            x = file.read(count, dtype='float32', always_2d=True).mean(axis=1)
            x = convert(x, src, rate)[:right-left]
            if len(x) != right-left or not np.isfinite(x).all():
                raise ValueError(f'Invalid input at {start / rate:.2f}s')
            y = np.zeros_like(x) if np.max(np.abs(x)) < 1e-7 else process(x)
            if len(y) != len(x) or not np.isfinite(y).all():
                raise ValueError(f'Invalid output at {start / rate:.2f}s')
            cut = min(start + step, length)
            if name == 'resemble' and cut + rate // 2 < length:
                # The neural vocoder can change phase. Prefer a pause for each edit.
                positions = np.arange(cut - rate // 2, cut + rate // 2, rate // 100)
                radius = int(.03 * rate)
                cut = int(min(positions, key=lambda t: np.mean(
                    x[t-left-radius:t-left+radius] ** 2)))
            fade = int(.03 * rate) if name == 'resemble' else rate // 5
            block = y[previous-left:cut-left].copy()
            if carry is not None:
                if len(carry) not in (0, fade):
                    raise ValueError('Invalid overlap')
                weight = np.linspace(0, 1, len(carry))
                blended = carry * (1 - weight) + y[previous-left-len(carry):previous-left] * weight
                writer.write(blended)
            if cut == length:
                writer.write(block)
            else:
                writer.write(block[:-fade])
                carry = block[-fade:].copy()
            previous = cut
            if start == 0 or cut == length or (start // step) % 10 == 0:
                print(f'{name}  {cut / rate:.1f} / {length / rate:.1f} s', flush=True)
        if writer.tell() != length:
            raise ValueError('Duration changed in restoration')


def match_input(path, output):
    # A fixed pre-master reference prevents accidental differences in compression.
    loudness, _ = master.measure(path)
    if loudness <= -69:
        raise ValueError('Insufficient signal')
    gain = min(18, PRE_LEVEL - loudness)
    master.run(*master.FF, '-v', 'error', '-i', path, '-af', f'volume={gain:.1f}dB',
               '-ar', '48000', '-ac', '1', '-c:a', 'pcm_f32le', '-rf64', 'auto', output)


def speech_level(path):
    """95th percentile of 50 ms RMS, falling back to active frames for sparse speech."""
    levels = []
    with sf.SoundFile(path) as src:
        for block in src.blocks(blocksize=10 * src.samplerate, dtype='float32', always_2d=True):
            x = convert(block.mean(axis=1), src.samplerate, 48000)
            if len(x) < 2400:
                if levels:
                    break
                x = np.pad(x, (0, 2400 - len(x)))
            levels.append(np.sqrt(np.mean(x[:len(x)//2400*2400].reshape(-1, 2400)**2, axis=1)))
    rms = np.concatenate(levels)
    level = np.percentile(rms, 95)
    if level < 1e-6:
        active = rms[rms >= 1e-6]
        if not len(active):
            raise ValueError('Sinal insuficiente.')
        level = np.percentile(active, 95)
    return level


def combinado(source, raw, models, tmp):
    # Recover the original speech level before the level-sensitive adaptive filter.
    clear, matched, scaled = [tmp / n for n in ('clear.wav', 'clear-level.wav', 'scaled.wav')]
    with engine('clearvoice', models) as process:
        render(source, clear, process, 'clearvoice')
    match_input(clear, matched)
    clear.unlink()
    gain = speech_level(source) / speech_level(matched)
    with sf.SoundFile(scaled, 'w', 48000, 1, subtype='FLOAT', format='RF64') as dst:
        for block in sf.blocks(matched, blocksize=480000, dtype='float32'):
            dst.write(block * gain)
    matched.unlink()
    with engine('profile', models) as eq:
        render(scaled, raw, eq, 'profile')
    scaled.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('-o', '--output', type=Path)
    parser.add_argument('--engine', choices=['combinado', 'profile', *WEIGHTS], default='combinado')
    parser.add_argument('--strength', type=float, help='Intensidade do Timbre C, de 0 a 1 (padrão 1)')
    parser.add_argument('--models', type=Path, default=LAB / 'models')
    parser.add_argument('--master', choices=['sala-plus', 'none'], default='sala-plus')
    parser.add_argument('--distant', action='append', metavar='START-END', default=[],
                        help='Treat distant speech within this range of seconds, using ClearVoice')
    args = parser.parse_args()
    if args.strength is not None and (args.engine != 'combinado' or args.master == 'none'
                                      or not 0 <= args.strength <= 1):
        parser.error('Use --strength de 0 a 1 com a master do Combinado.')
    if args.distant and args.engine != 'profile':
        parser.error('Use --distant with --engine profile')
    source = args.source.expanduser().absolute()
    suffix = '-Sala-Plus' if args.master == 'sala-plus' else '-restored'
    full = args.engine == 'combinado' and args.master != 'none'
    if full:
        suffix = '-Sala-Plus-Timbre-C'
    dest = (args.output or source.with_name(f'{source.stem}-{args.engine}{suffix}.wav')).expanduser().absolute()
    if not source.is_file() or not dest.parent.is_dir() or dest.suffix.lower() != '.wav' or dest.exists():
        parser.error('Choose a readable source and a new WAV path in an existing folder.')
    with tempfile.TemporaryDirectory(dir=dest.parent) as directory:
        tmp = Path(directory)
        raw, matched = tmp / 'restored.wav', tmp / 'level.wav'
        if args.engine == 'combinado':
            combinado(source, raw, args.models, tmp)
        else:
            with engine(args.engine, args.models) as process:
                render(source, raw, process, args.engine)
        if args.distant:
            from restoration.distant import correct
            correct(source, raw, args.distant, args.models, convert, render, tmp)
        match_input(raw, matched)
        raw.unlink()
        if full:
            from timbre import finish
            sala = tmp / 'sala.wav'
            master.master(matched, sala, tmp)
            finish(sala, dest, 1 if args.strength is None else args.strength)
        elif args.master == 'sala-plus':
            master.master(matched, dest, tmp)
        else:
            os.link(matched, dest)
            print(dest)


if __name__ == '__main__':
    main()
