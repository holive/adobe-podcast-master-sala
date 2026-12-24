#!/usr/bin/env python3
"""Master local para WAV exportado pelo Adobe Podcast."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
RAW = ['-f', 'f32le', '-ar', '48000', '-ac', '1']
FF = ['ffmpeg', '-nostdin', '-nostats', '-hide_banner', '-xerror', '-n']


def run(*args):
    subprocess.run(args, check=True)


def measure(path, raw=False):
    filters = 'ebur128=framelog=verbose' if raw else 'ebur128=peak=true:framelog=verbose'
    args = FF + (RAW if raw else []) + ['-i', path, '-af', filters, '-f', 'null', '-']
    result = subprocess.run(args, stderr=subprocess.PIPE, text=True)
    if result.returncode:
        raise SystemExit(result.stderr)
    level = float(re.search(r'I:\s+([-\d.]+) LUFS', result.stderr)[1])
    if raw:
        return level
    peak = float(re.search(r'Peak:\s+([-\d.inf]+) dBFS', result.stderr)[1])
    return level, peak


def master(source, dest, tmp):
    for name in ('voice', 'room'):
        run('clang', '-O3', '-framework', 'Accelerate', ROOT / (name + '.c'), '-o', tmp / name)
    mono, voice, dry, mix = [tmp / name for name in ('mono.raw', 'voice.raw', 'dry.raw', 'mix.raw')]
    run(*FF, '-v', 'error', '-i', source, '-map', '0:a:0', *RAW, mono)
    size = mono.stat().st_size
    run(tmp / 'voice', mono, voice)
    mono.unlink()
    level = measure(voice, raw=True)
    if level <= -69:
        raise SystemExit('Sinal insuficiente para normalizar.')
    gain = min(18, -19 - level)
    # Reproduz a etapa intermediária de 24 bits da edição aprovada.
    chain = (f'volume={gain:.1f}dB,alimiter=limit=0.8:level=false:latency=true:attack=5:release=75')
    pcm = tmp / 'dry.pcm'
    run(*FF, '-v', 'error', *RAW, '-i', voice, '-af', chain, '-f', 's24le', pcm)
    voice.unlink()
    run(*FF, '-v', 'error', '-f', 's24le', '-ar', '48000', '-ac', '1', '-i', pcm, *RAW, dry)
    pcm.unlink()
    if dry.stat().st_size != size:
        raise SystemExit('A duração mudou durante a masterização.')
    run(tmp / 'room', dry, mix)
    dry.unlink()
    final = tmp / 'final.wav'
    run(*FF, '-v', 'error', *RAW, '-i', mix, '-c:a', 'pcm_s24le', '-rf64', 'auto', final)
    loudness, peak = measure(final)
    if peak > -1:
        safe = tmp / 'safe.wav'
        run(*FF, '-v', 'error', *RAW, '-i', mix, '-af',
            'alimiter=limit=0.75:level=false:latency=true:attack=5:release=75',
            '-c:a', 'pcm_s24le', '-rf64', 'auto', safe)
        final = safe
        loudness, peak = measure(final)
    if peak >= 0:
        raise SystemExit('Pico excessivo. Verifique a entrada.')
    os.link(final, dest)
    print(f'{dest}\n{size / 192000:.3f} s | {loudness:.1f} LUFS | {peak:.1f} dBTP')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('entrada', type=Path)
    parser.add_argument('-o', '--saida', type=Path)
    args = parser.parse_args()
    source = args.entrada.expanduser().absolute()
    dest = (args.saida or source.with_name(source.stem + '-Podcast-Sala.wav')).expanduser().absolute()
    if not source.is_file() or dest.suffix.lower() != '.wav' or dest.exists():
        parser.error('Confira a entrada e escolha uma saída WAV que ainda não exista.')
    with tempfile.TemporaryDirectory(dir=dest.parent) as folder:
        master(source, dest, Path(folder))
