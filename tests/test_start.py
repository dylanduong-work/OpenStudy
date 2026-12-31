from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import ANY, patch

import start


class LauncherTests(unittest.TestCase):
    def setUp(self):
        quiet = StringIO()
        self.enterContext(redirect_stdout(quiet))
        self.enterContext(redirect_stderr(quiet))

    def test_setup_only_installs_only_requested_features(self):
        python = Path("venv_python")
        for options, speech, scripts in (
            ([], False, []),
            (["--speech"], True, ["setup_model.py"]),
            (["--questions"], False, ["setup_questions.py"]),
            (["--all"], True, ["setup_model.py", "setup_questions.py"]),
        ):
            with (
                self.subTest(options=options),
                patch.object(start, "prepare_environment", return_value=python) as prepare,
                patch.object(start, "run") as run,
                patch.object(start, "start_server") as server,
            ):
                self.assertEqual(start.main(["--setup-only", *options]), 0)
                prepare.assert_called_once_with(speech)
                self.assertEqual([call.args for call in run.call_args_list], [(python, script) for script in scripts])
                server.assert_not_called()

    @patch.object(start, "start_server")
    @patch.object(start, "prepare_environment")
    def test_custom_port_without_opening_a_browser(self, prepare, server):
        with patch.dict(start.os.environ, {"PORT": "8766"}):
            self.assertEqual(start.main(["--no-browser"]), 0)
        server.assert_called_once_with(prepare.return_value, 8766, open_browser=False)
        with patch.dict(start.os.environ, {"PORT": "65536"}):
            self.assertEqual(start.main([]), 1)
        self.assertEqual(server.call_count, 1)
        prepare.assert_called_once_with(False)

    @patch.object(start, "installed_packages", return_value="packages")
    @patch.object(start, "run")
    def test_requirements_change_invalidates_receipt(self, run, packages):
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(start, "ROOT", directory))
        venv = directory / ".venv"
        python = venv / ("Scripts/python.exe" if start.os.name == "nt" else "bin/python")
        python.parent.mkdir(parents=True)
        python.touch()
        requirements = directory / start.BASE_REQUIREMENTS
        requirements.write_text("a==1\n", encoding="utf-8")
        run.return_value = SimpleNamespace(returncode=0)

        self.assertEqual(start.prepare_environment(False), python)
        self.assertEqual(start.prepare_environment(False), python)
        run.assert_called_once_with(
            python, "-I", "-m", "pip", "--disable-pip-version-check", "install", "-r", start.BASE_REQUIREMENTS,
            "--dry-run", "--no-index", capture_output=True,
        )

        requirements.write_text("a==2\n", encoding="utf-8")
        run.reset_mock()
        run.side_effect = [SimpleNamespace(returncode=1), SimpleNamespace(returncode=0)]
        self.assertEqual(start.prepare_environment(False), python)
        self.assertEqual(run.call_count, 2)
        self.assertNotIn("--no-index", run.call_args.args)
        self.assertEqual(run.call_args.kwargs, {"check": True})

        run.reset_mock(side_effect=True)
        packages.return_value = "packages changed"
        self.assertEqual(start.prepare_environment(False), python)
        run.assert_called_once()
        self.assertIn("--no-index", run.call_args.args)

    @patch.object(start.subprocess, "Popen")
    @patch.object(start.webbrowser, "open")
    @patch.object(start, "openstudy_ready", return_value=True)
    def test_existing_openstudy_is_reused(self, ready, browser, spawn):
        start.start_server(Path("python"), 8765, open_browser=True)
        ready.assert_called_once_with(8765)
        browser.assert_called_once_with("http://127.0.0.1:8765")
        spawn.assert_not_called()

    @patch.object(start.subprocess, "Popen")
    @patch.object(start.socket, "create_connection")
    @patch.object(start, "openstudy_ready", return_value=False)
    def test_another_service_on_the_port_is_reported(self, _ready, connection, spawn):
        with self.assertRaisesRegex(ValueError, "Port 8765 is already in use"):
            start.start_server(Path("python"), 8765, open_browser=False)
        connection.assert_called_once_with(("127.0.0.1", 8765), timeout=ANY)
        spawn.assert_not_called()
