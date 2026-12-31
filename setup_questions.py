"""One-time local installation. The application never downloads models on its own."""
import hashlib
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent / 'models' / 'questions'
REVISION = 'a06e946bb6b655725eafa393f4a9745d460374c9'
MODEL = f'https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/{REVISION}/Qwen3-4B-Instruct-2507-Q4_K_M.gguf'
MODEL_HASH = '3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597'
RUNTIME = 'https://github.com/ggml-org/llama.cpp/releases/download/b13852/llama-b13852-bin-macos-arm64.tar.gz'
RUNTIME_HASH = '4c99ede323ea8b9ffcb6a87f809e2f9e343154f82f41163d0eeebd4b9b29337a'


def fetch(url, name, digest):
    target = ROOT / name

    def matches(path):
        with path.open('rb') as stream:
            return hashlib.file_digest(stream, 'sha256').hexdigest() == digest

    if target.exists() and matches(target):
        return target
    print(f'Downloading {name}…', flush=True)
    partial = ROOT / (name + '.part')
    subprocess.run(['curl', '--fail', '--location', '--retry', '3', '--continue-at', '-',
                    '--output', str(partial), url], check=True)
    if not matches(partial):
        partial.unlink()
        raise ValueError(f'Invalid SHA-256 for {name}. Run setup_questions.py again.')
    partial.replace(target)
    return target


def install():
    ROOT.mkdir(parents=True, exist_ok=True)
    if not os.environ.get('OPENSTUDY_LLM_BIN'):
        if (platform.system(), platform.machine()) != ('Darwin', 'arm64'):
            raise SystemExit('Set OPENSTUDY_LLM_BIN to the path of llama-completion first.')
        runtime = ROOT / 'runtime'
        if not (runtime / 'llama-completion').is_file():
            archive = fetch(RUNTIME, 'llama.tgz', RUNTIME_HASH)
            with tempfile.TemporaryDirectory(dir=ROOT) as temp:
                subprocess.run(['tar', '-xzf', str(archive), '-C', temp, '--strip-components=1'], check=True)
                shutil.copytree(temp, runtime, symlinks=True, dirs_exist_ok=True)
    if not os.environ.get('OPENSTUDY_LLM_MODEL'):
        fetch(MODEL, 'qwen.gguf', MODEL_HASH)
    import local_llm
    if not local_llm.available():
        raise SystemExit('Check the llama-completion executable and GGUF model paths.')
    print('Local questions ready. Refresh OpenStudy.')


if __name__ == '__main__':
    install()
