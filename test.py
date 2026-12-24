"""Teste local com o WAV de um minuto e a referência aprovada."""
from array import array
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys

master = Path(__file__).with_name("master.py")


def samples(path):
    data = subprocess.check_output(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-"])
    return array("f", data)


with TemporaryDirectory() as tmp:
    source, reference = sys.argv[1:]
    out = Path(tmp) / "master.wav"
    command = [sys.executable, master, source, "-o", out]
    subprocess.run(command, check=True)
    actual, expected = samples(out), samples(reference)
    assert len(actual) == len(expected) == 60 * 48000
    assert max(abs(a - b) for a, b in zip(actual, expected)) < 1e-6
    assert subprocess.run(command, stderr=subprocess.PIPE).returncode != 0
    assert samples(out) == actual
    long = Path(tmp) / "dois minutos.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-stream_loop", "1", "-i", source,
                    "-c:a", "copy", long], check=True)
    result = Path(tmp) / "longo.wav"
    subprocess.run([sys.executable, master, long, "-o", result], check=True)
    audio = samples(result)
    assert len(audio) == 120 * 48000
    assert max(audio[len(actual):]) > 0.05
    print("Referência, proteção contra sobrescrita e duração verificadas.")
