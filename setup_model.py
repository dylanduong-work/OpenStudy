"""Explicit one-time download for offline multilingual transcription."""
import hashlib
import os
from pathlib import Path
import shutil
import tempfile
from urllib.request import urlopen

REVISION = 'd90ca5fe260221311c53c58e660288d3deb8d356'
BASE = f'https://huggingface.co/Systran/faster-whisper-tiny/resolve/{REVISION}'
SIZES = {'config.json': 2249, 'tokenizer.json': 2203239, 'vocabulary.txt': 459861, 'model.bin': 75538270}
CHECKSUMS = {
    'config.json': 'a73a28cdfe1c43ccc7202fa333d1f89c202477271407ae9a7f19afa52039cac8',
    'model.bin': 'dcb76c6586fc06cbdac6dd21f14cfd129cc4cdd9dce19bf4ffa62e59cbe6e6d1',
    'tokenizer.json': 'fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab',
    'vocabulary.txt': '34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913',
}


def install():
    target = Path(__file__).resolve().parent / 'models' / 'tiny'
    target.mkdir(parents=True, exist_ok=True)
    for name, size in SIZES.items():
        path = target / name
        def valid(file):
            if not file.is_file() or file.stat().st_size != size:
                return False
            with file.open('rb') as stream:
                return hashlib.file_digest(stream, 'sha256').hexdigest() == CHECKSUMS[name]

        if valid(path):
            continue
        print(f'Downloading {name} ({size:,} bytes)…', flush=True)
        with tempfile.TemporaryDirectory(dir=target) as work:
            tmp = Path(work) / name
            with urlopen(f'{BASE}/{name}', timeout=120) as response, tmp.open('wb') as stream:
                shutil.copyfileobj(response, stream)
            if not valid(tmp):
                raise ValueError(f'Invalid download for {name}. Run setup_model.py again.')
            os.replace(tmp, path)
    print(f'Transcription model ready in {target}')


if __name__ == '__main__':
    install()
