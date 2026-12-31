"""Install and start OpenStudy with the Python standard library."""

import argparse
from hashlib import sha256
from http.client import HTTPConnection, HTTPException
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from tempfile import NamedTemporaryFile
from time import monotonic, sleep
import webbrowser


ROOT = Path(__file__).resolve().parent
HOST = "127.0.0.1"
BASE_REQUIREMENTS = "requirements.txt"
SPEECH_REQUIREMENTS = "requirements-transcription.txt"


def run(python, *args, **options):
    return subprocess.run([python, *args], cwd=ROOT, **options)


def installed_packages(python):
    # If the user adds or removes a package, check the requirements again.
    probe = """
from importlib.metadata import distributions

for package in sorted((p.metadata['Name'], p.version) for p in distributions()):
    print(package)
"""
    result = run(python, "-I", "-c", probe, check=True, stdout=subprocess.PIPE)
    return sha256(result.stdout).hexdigest()


def prepare_environment(speech):
    directory = ROOT / ".venv"
    python = directory / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    created = not python.is_file()
    if created:
        print("Creating the OpenStudy virtual environment…", flush=True)
        run(sys.executable, "-m", "venv", directory, check=True)

    requirements = [BASE_REQUIREMENTS]
    if speech:
        requirements.append(SPEECH_REQUIREMENTS)
    expected = {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in requirements}
    receipt = directory / "openstudy-install.json"
    try:
        cached = json.loads(receipt.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cached = {}
    packages = installed_packages(python)
    if isinstance(cached, dict) and cached.get("packages") == packages:
        previous = cached.get("requirements", {})
        if isinstance(previous, dict) and all(previous.get(name) == value for name, value in expected.items()):
            return python

    pip = ("-I", "-m", "pip", "--disable-pip-version-check", "install", "-r", requirements[-1])
    # Reuse a manually installed environment, even with no internet connection.
    if created or run(python, *pip, "--dry-run", "--no-index", capture_output=True).returncode:
        print("Installing OpenStudy packages. First-time setup needs internet access.", flush=True)
        run(python, *pip, check=True)
        packages = installed_packages(python)

    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory, delete=False) as stream:
        temporary = Path(stream.name)
        json.dump({"packages": packages, "requirements": expected}, stream)
    try:
        temporary.replace(receipt)
    finally:
        temporary.unlink(missing_ok=True)
    return python


def openstudy_ready(port):
    connection = HTTPConnection(HOST, port, timeout=0.5)
    try:
        connection.request("GET", "/api/status")
        response = connection.getresponse()
        if response.status != 200:
            return False
        status = json.loads(response.read(8192))
        return isinstance(status, dict) and all(isinstance(status.get(name), bool) for name in ("transcription", "llm"))
    except (OSError, HTTPException, ValueError):
        return False
    finally:
        connection.close()


def start_server(python, port, open_browser):
    url = f"http://{HOST}:{port}"

    def show_address():
        print(f"OpenStudy is ready at {url}", flush=True)
        if open_browser:
            try:
                webbrowser.open(url)
            except webbrowser.Error:
                pass

    if openstudy_ready(port):
        show_address()
        return
    try:
        with socket.create_connection((HOST, port), timeout=0.5):
            occupied = True
    except OSError:
        occupied = False
    if occupied:
        raise ValueError(f"Port {port} is already in use. Set PORT to a free port and retry.")

    server = subprocess.Popen([python, "app.py"], cwd=ROOT, env={**os.environ, "PORT": str(port)})
    try:
        deadline = monotonic() + 30
        while monotonic() < deadline:
            if openstudy_ready(port):
                show_address()
                if server.poll() is None and server.wait():
                    raise ValueError("The OpenStudy server stopped unexpectedly. Check the output above.")
                return
            if server.poll() is not None:
                raise ValueError("The OpenStudy server could not start. Check the output above.")
            sleep(0.2)
        raise ValueError(f"OpenStudy did not respond at {url} within 30 seconds.")
    finally:
        if server.poll() is None:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Set up and run OpenStudy on this computer.")
    parser.add_argument("--speech", action="store_true", help="install local speech recognition")
    parser.add_argument("--questions", action="store_true", help="install the local question model and runtime")
    parser.add_argument("--all", action="store_true", help="install both optional features")
    parser.add_argument("--no-browser", action="store_true", help="print the address without opening a browser")
    parser.add_argument("--setup-only", action="store_true", help="install the requested features and exit")
    args = parser.parse_args(argv)
    if sys.version_info < (3, 11):
        parser.error("OpenStudy needs Python 3.11 or later.")

    try:
        if not args.setup_only:
            port = os.environ.get("PORT", "8765")
            if not port.isascii() or not port.isdigit() or not 1 <= int(port) <= 65535:
                raise ValueError("Set PORT to a number from 1 to 65535.")
        speech = args.speech or args.all
        python = prepare_environment(speech)
        if speech:
            run(python, "setup_model.py", check=True)
        if args.questions or args.all:
            run(python, "setup_questions.py", check=True)
        if args.setup_only:
            print("OpenStudy setup is complete.")
        else:
            start_server(python, int(port), open_browser=not args.no_browser)
    except KeyboardInterrupt:
        print("\nOpenStudy stopped.")
    except subprocess.CalledProcessError:
        print("OpenStudy setup could not finish. Check the output above and run the launcher again.", file=sys.stderr)
        return 1
    except (OSError, ValueError) as error:
        print(f"OpenStudy could not start. {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
