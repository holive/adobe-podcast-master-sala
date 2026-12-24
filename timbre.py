"""Aplica o timbre C ao WAV mono de 48 kHz que já passou pela Sala Plus."""
import argparse
import os
from pathlib import Path
import tempfile

import numpy as np
from scipy import signal
import soundfile as sf

import master

RATE = 48000
HALF = 4096
HZ = [0, 55, 78, 94, 105, 115, 125, 135, 148, 160, 180, 205, 235, 285,
      335, 400, 700, 950, 1200, 1650, 2100, 2600, 3000, 4000, 6000, 8500,
      12000, 18000, 24000]
DB = [0, 1, 4, 6, 5.5, 4.1, 3.2, 2.6, 1.7, .5, -.4, 0, 0, .45, .3,
      -.25, -.27, -.55, -.85, -1.35, -1.16, -.65, -.48, -.35, -.45, -.38,
      -.3, 0, 0]


def equalize(src, dst, strength, block=60 * RATE):
    if not 0 <= strength <= 1:
        raise ValueError('Use uma intensidade entre 0 e 1.')
    if src.channels != 1 or src.samplerate != RATE or not len(src):
        raise ValueError('Use a saída mono de 48 kHz da Sala Plus.')
    taps = signal.firwin2(2 * HALF + 1, HZ, 10 ** (np.array(DB) * strength / 20), fs=RATE)
    # Inclua o contexto dos dois lados para compensar o atraso sem emendas audíveis.
    for start in range(0, len(src), block):
        left = max(0, start - HALF)
        end = min(start + block, len(src))
        src.seek(left)
        x = src.read(end + HALF - left, dtype='float32')
        if not np.isfinite(x).all():
            raise ValueError('Amostras inválidas.')
        y = signal.oaconvolve(x, taps, mode='same')
        dst.write(y[start-left:end-left])


def finish(source, dest, strength=1.0):
    if dest.exists() or dest.suffix.lower() != '.wav':
        raise ValueError('Escolha um novo arquivo WAV.')
    with tempfile.TemporaryDirectory(dir=dest.parent) as directory:
        tmp = Path(directory)
        filtered, final = tmp / 'eq.wav', tmp / 'final.wav'
        with sf.SoundFile(source) as src, sf.SoundFile(
                filtered, 'w', RATE, 1, subtype='DOUBLE', format='RF64') as dst:
            equalize(src, dst, strength)
            frames = len(src)
        level, peak = master.measure(filtered)
        if level <= -69 or not np.isfinite([level, peak]).all():
            raise ValueError('Sinal insuficiente.')
        gain = 10 ** (min(-19 - level, -1.1 - peak, 18) / 20)
        fmt = 'RF64' if frames * 3 + 4096 >= 2**32 else 'WAV'
        with sf.SoundFile(final, 'w', RATE, 1, subtype='PCM_24', format=fmt) as dst:
            for samples in sf.blocks(filtered, blocksize=RATE * 10):
                dst.write(samples * gain)
        level, peak = master.measure(final)
        if peak > -1 or sf.info(final).frames != frames:
            raise ValueError('Verifique o pico ou a duração.')
        os.link(final, dest)
        print(f'{dest} | {frames/RATE:.3f} s | {level:.1f} LUFS | {peak:.1f} dBTP')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('-o', '--output', required=True, type=Path)
    parser.add_argument('--strength', type=float, default=1, help='0 a 1, padrão 1 (C)')
    args = parser.parse_args()
    finish(args.source, args.output, args.strength)
