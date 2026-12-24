"""Regressão do Combinado com o minuto bruto e a versão C aprovada."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys

import numpy as np
import soundfile as sf

from master import measure

CLI = Path(__file__).with_name("master.py")


def check(out, reference):
    actual, rate = sf.read(out)
    expected, ref_rate = sf.read(reference)
    assert rate == ref_rate == 48000
    assert actual.shape == expected.shape == (60 * rate,)
    assert sf.info(out).subtype == 'PCM_24'
    # CPU inference can vary slightly. Compare the aligned residual to the voice.
    error = actual - expected
    ratio = np.linalg.norm(error) / np.linalg.norm(expected)
    assert ratio < 10 ** (-55 / 20), ratio
    assert np.max(np.abs(error)) < .02
    level, peak = measure(out)
    assert abs(level + 19) < .15 and abs(peak + 2.3) < .25
    print(f'Erro relativo RMS {ratio:.3%} | {level:.1f} LUFS | {peak:.1f} dBTP')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('reference', type=Path)
    parser.add_argument('--long', action='store_true')
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        out = Path(tmp) / 'master.wav'
        command = [sys.executable, CLI, args.source, '-o', out]
        subprocess.run(command, check=True)
        check(out, args.reference)
        before = out.read_bytes()
        assert subprocess.run(command, stderr=subprocess.PIPE).returncode != 0
        assert out.read_bytes() == before
        if args.long:
            long = Path(tmp) / 'dois minutos.wav'
            subprocess.run(['ffmpeg', '-v', 'error', '-stream_loop', '1', '-i', args.source,
                            '-c:a', 'copy', long], check=True)
            result = Path(tmp) / 'longo.wav'
            subprocess.run([sys.executable, CLI, long, '-o', result], check=True)
            assert sf.info(result).frames == 120 * 48000
            assert np.max(sf.read(result, start=60 * 48000)[0]) > .05


if __name__ == '__main__':
    main()
