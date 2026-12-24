"""Explicit, one-time download of ClearVoice or an optional checkpoint."""
import argparse
from pathlib import Path
import subprocess
import tempfile

from .engines import WEIGHTS, verify


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--engine', choices=WEIGHTS, default='clearvoice')
    args = parser.parse_args()
    args.folder.mkdir(parents=True, exist_ok=True)
    url, filename, checksum = WEIGHTS[args.engine]
    path = args.folder / filename
    if not path.exists():
        with tempfile.TemporaryDirectory(dir=args.folder) as directory:
            tmp = Path(directory) / filename
            subprocess.run(['curl', '--fail', '--location', '--retry', '3', '--proto', '=https',
                            'https://huggingface.co/' + url, '--output', tmp], check=True)
            verify(tmp, checksum)
            path.hardlink_to(tmp)
    verify(path, checksum)
    print(f'OK {path}')


if __name__ == '__main__':
    main()
