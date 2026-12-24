"""Verificação com os arquivos locais do teste de escuta."""
from pathlib import Path
import sys
import tempfile

import numpy as np
import soundfile as sf

from timbre import RATE, equalize, finish


def check(source, reference):
    with tempfile.TemporaryDirectory() as directory:
        result = Path(directory) / 'C.wav'
        finish(source, result)
        assert sf.info(result).subtype == 'PCM_24'
        assert sf.info(result).frames == sf.info(source).frames
        assert sf.info(result).samplerate == sf.info(reference).samplerate == RATE
        np.testing.assert_allclose(sf.read(result)[0], sf.read(reference)[0],
                                   rtol=0, atol=2**-22)
        try:
            finish(source, result)
        except ValueError:
            pass
        else:
            raise AssertionError('Destino existente aceito')
        for strength in (0.5, 1):
            outputs = []
            for block in (RATE * 60, RATE * 3 + 7):
                with sf.SoundFile(source) as src, sf.SoundFile(
                        Path(directory) / 'tmp.wav', 'w+', RATE, 1, subtype='DOUBLE') as dst:
                    equalize(src, dst, strength, block)
                    dst.seek(0)
                    outputs.append(dst.read())
            np.testing.assert_allclose(*outputs, rtol=0, atol=1e-6)


if __name__ == '__main__':
    check(*map(Path, sys.argv[1:]))
