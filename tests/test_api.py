import importlib.util
import io
import json
import shutil
import sqlite3
import subprocess
import tempfile
import time
import unittest
import wave
import zipfile
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import quote
from unittest.mock import patch

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from app import Transcriber, _decode_media, create_app
from engine import SourceError

MUTATION = {"X-OpenStudy": "1"}


PDF_TEXT = (
    b"Retrieval practice is the act of recalling knowledge from memory.",
    b"Spaced repetition is the practice of reviewing material at longer intervals.",
)


def make_pdf(sentences=PDF_TEXT, password=None):
    writer = PdfWriter()
    for sentence in sentences:
        page = writer.add_blank_page(width=612, height=792)
        if sentence is None:
            continue
        font = DictionaryObject({
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        })
        page[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({NameObject("/F1"): font}),
        })
        content = DecodedStreamObject()
        content.set_data(b"BT /F1 12 Tf 50 550 Td (" + sentence + b") Tj ET")
        page.replace_contents(content)
    if password is not None:
        writer.encrypt(password)
    output = io.BytesIO()
    writer.write(output)
    output.seek(0)
    return output


def make_wave():
    output = io.BytesIO()
    with wave.open(output, "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(8000)
        writer.writeframes(b"\x00\x00" * 16_000)
    output.seek(0)
    return output


class OpenStudyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.config = {
            "TESTING": True,
            "DATA_DIRECTORY": self.directory / "library",
            "MODEL_DIRECTORY": self.directory / "model",
            "DEMO_DIRECTORY": None,
        }
        self.client = create_app(self.config).test_client()

    def add(self, **data):
        result = self.client.post("/api/lectures", data=data, headers=MUTATION)
        self.assertEqual(result.status_code, 201, result.get_json())
        return result.get_json()

    def lecture(self, summary):
        return self.client.get(f"/api/lectures/{summary['id']}").get_json()

    def update(self, lecture, card, **patch):
        response = self.client.patch(
            f"/api/lectures/{lecture['id']}/cards/{card['id']}", json=patch, headers=MUTATION,
        )
        self.assertEqual(response.status_code, 200, response.get_json())
        return response.get_json()

    def test_pdf_export_has_only_verified_cards_and_matching_evidence(self):
        lecture = self.lecture(self.add(file=(make_pdf(), "Study methods.pdf")))
        self.assertEqual(lecture["status"], "ready")
        self.assertEqual([segment["page"] for segment in lecture["segments"]], [1, 2])
        self.assertEqual(len(lecture["cards"]), 2)
        first, second = lecture["cards"]
        self.assertEqual(second["source"], lecture["segments"][1]["id"])
        self.assertFalse(first["verified"])
        prefix = f"/api/lectures/{lecture['id']}"
        self.assertEqual(self.client.get(f"{prefix}/export.apkg").status_code, 409)
        self.update(lecture, second, verified=True)
        self.assertEqual(self.lecture(lecture)["verifiedCount"], 1)
        notes = self.client.get(f"{prefix}/export.md")
        self.assertIn(b"Source: Page 2", notes.data)
        export_temp = self.directory / "export-temp"
        export_temp.mkdir()
        with patch.object(tempfile, "tempdir", str(export_temp)):
            response = self.client.get(f"{prefix}/export.apkg")
        self.assertEqual(list(export_temp.iterdir()), [])
        with response:
            self.assertEqual(response.status_code, 200)
            with zipfile.ZipFile(io.BytesIO(response.data)) as package:
                collection = self.directory / "collection.anki2"
                collection.write_bytes(package.read("collection.anki2"))
            with closing(sqlite3.connect(collection)) as db:
                fields = [row[0] for row in db.execute("SELECT flds FROM notes")]
            self.assertEqual(len(fields), 1)
            self.assertIn(second["front"], fields[0])
            self.assertIn("Page 2", fields[0])
        edited = self.update(lecture, second, front="  New question  ", back="New answer")
        self.assertEqual(edited["front"], "New question")
        self.assertFalse(edited["verified"])
        self.assertEqual(self.lecture(lecture)["verifiedCount"], 0)
        with self.client.get(f"{prefix}/file", headers={"Range": "bytes=0-5"}) as pdf:
            self.assertEqual(pdf.status_code, 206)
            self.assertEqual(pdf.data, b"%PDF-1")

    def test_export_escapes_anki_field_separators_and_literal_sound_tags(self):
        lecture = self.lecture(self.add(text="A polymer is a molecule made of repeating units."))
        card = lecture["cards"][0]
        self.update(lecture, card, front="What is a <polymer>?", back="A chain\x1f of units [sound:literal.mp3]")
        self.update(lecture, card, verified=True)
        with self.client.get(f"/api/lectures/{lecture['id']}/export.apkg") as response:
            with zipfile.ZipFile(io.BytesIO(response.data)) as package:
                collection = self.directory / "collection.anki2"
                collection.write_bytes(package.read("collection.anki2"))
        with closing(sqlite3.connect(collection)) as db:
            fields = db.execute("SELECT flds FROM notes").fetchone()[0].split("\x1f")
        self.assertEqual(len(fields), 4)
        self.assertIn("&lt;polymer&gt;", fields[0])
        self.assertIn("&#91;sound:literal.mp3]", fields[1])

    def test_verification_rejects_a_stale_card_revision(self):
        lecture = self.lecture(self.add(text="A polymer is a molecule made of repeating units."))
        card = lecture["cards"][0]
        self.update(lecture, card, front=card["front"], back="A chain of units.")
        endpoint = f"/api/lectures/{lecture['id']}/cards/{card['id']}"
        old_revision = quote(json.dumps([card["front"], card["back"]]))
        stale = self.client.patch(
            endpoint, json={"verified": True}, headers={**MUTATION, "X-Card-Revision": old_revision},
        )
        self.assertEqual(stale.status_code, 409)
        self.assertEqual(self.lecture(lecture)["verifiedCount"], 0)
        new_revision = quote(json.dumps([card["front"], "A chain of units."]))
        current = self.client.patch(
            endpoint, json={"verified": True}, headers={**MUTATION, "X-Card-Revision": new_revision},
        )
        self.assertEqual(current.status_code, 200)
        self.assertTrue(current.get_json()["verified"])
        body_revision = self.client.patch(
            endpoint, json={"verified": True, "revision": [card["front"], "A chain of units."]}, headers=MUTATION,
        )
        self.assertEqual(body_revision.status_code, 200)

    def test_vietnamese_text_persists_and_deletion_removes_original(self):
        lecture = self.lecture(self.add(
            text="Thẩm thấu là quá trình nước đi qua màng bán thấm.",
            title="  Sinh học  ",
        ))
        self.assertEqual(lecture["title"], "Sinh học")
        card = lecture["cards"][0]
        self.assertEqual(card["front"], "Theo bài giảng, Thẩm thấu là gì?")
        self.assertEqual(card["back"], "quá trình nước đi qua màng bán thấm")
        self.assertIn(card["back"], lecture["segments"][0]["text"])
        self.assertEqual(create_app(self.config).test_client().get("/api/lectures").get_json()[0]["id"], lecture["id"])
        endpoint = f"/api/lectures/{lecture['id']}"
        self.assertEqual(self.client.delete(endpoint, headers=MUTATION).get_json(), {"ok": True})
        self.assertEqual(self.client.get(endpoint).status_code, 404)
        self.assertEqual(list((self.config["DATA_DIRECTORY"] / "sources").iterdir()), [])

    def test_subtitle_import_keeps_fractional_times_and_unicode(self):
        content = (
            "WEBVTT\n\nintro\n00:01.250 --> 00:04.500 line:90%\n"
            "<v Giảng viên>Quang hợp là quá trình cây tạo ra đường.\n\n"
            "NOTE an editor comment\nIgnored text\n"
        )
        vtt = self.lecture(self.add(file=(io.BytesIO(content.encode()), "lecture.vtt")))
        self.assertEqual(vtt["segments"][0], {
            "id": "s1", "start": 1.25, "end": 4.5, "text": "Quang hợp là quá trình cây tạo ra đường.",
        })
        srt = "1\r\n00:01:02,300 --> 00:01:04,050\r\nA force is an interaction that changes motion.\r\n"
        other = self.lecture(self.add(file=(io.BytesIO(srt.encode("utf-16")), "lecture.srt")))
        self.assertEqual(other["segments"][0]["start"], 62.3)

    def test_invalid_import_and_mutations_have_actionable_errors(self):
        url = "/api/lectures"
        disallowed = self.client.post(url, data={"text": "a sentence"})
        self.assertEqual(disallowed.status_code, 403)
        cross_origin = self.client.post(url, headers={**MUTATION, "Origin": "http://other.test"})
        self.assertEqual(cross_origin.status_code, 403)
        untrusted_host = self.client.get(url, headers={"Host": "example.test"})
        self.assertEqual(untrusted_host.status_code, 400)
        unsupported = self.client.post(
            url, headers=MUTATION, data={"file": (io.BytesIO(b"file"), "file.exe")},
        )
        self.assertEqual(unsupported.status_code, 415)
        self.assertIn("error", unsupported.get_json())
        encrypted_or_invalid = self.add(file=(io.BytesIO(b"PDF"), "broken.pdf"))
        self.assertEqual(encrypted_or_invalid["status"], "error")
        self.assertTrue(encrypted_or_invalid["error"])
        with patch("app.local_llm.available", return_value=False):
            self.assertEqual(self.client.get("/api/status").get_json(), {"transcription": False, "llm": False})
        no_model = self.client.post(
            url, headers=MUTATION, data={"file": (make_wave(), "lecture.wav")},
        )
        self.assertEqual(no_model.status_code, 503)

    def test_background_audio_import_keeps_timestamp_and_range(self):
        def transcribe(file):
            self.assertTrue(file.is_file())
            return [{"text": "An enzyme is a biological catalyst.", "start": 0.25, "end": 1.5}]

        self.client = create_app({**self.config, "TRANSCRIBER": transcribe}).test_client()
        with patch("app._model_available", return_value=True):
            summary = self.add(file=(make_wave(), "lecture.wav"))
        self.assertEqual(summary["status"], "processing")
        for _ in range(100):
            lecture = self.lecture(summary)
            if lecture["status"] != "processing":
                break
            time.sleep(0.01)
        self.assertEqual(lecture["status"], "ready")
        segment = lecture["segments"][0]
        self.assertEqual((segment["start"], segment["end"]), (0.25, 1.5))
        with self.client.get(
            f"/api/lectures/{lecture['id']}/file", headers={"Range": "bytes=0-3"},
        ) as sample:
            self.assertEqual(sample.status_code, 206)
            self.assertEqual(sample.data, b"RIFF")
        self.update(lecture, lecture["cards"][0], verified=True)
        with self.client.get(f"/api/lectures/{lecture['id']}/export.apkg") as export:
            with zipfile.ZipFile(io.BytesIO(export.data)) as package:
                media = json.loads(package.read("media"))
                if shutil.which("ffmpeg"):
                    self.assertEqual(len(media), 1)
                    self.assertTrue(next(iter(media.values())).endswith(".mp3"))
                else:
                    self.assertEqual(media, {})

    def test_slide_import_interpolates_blank_page_and_replaces_deck(self):
        def transcribe(_file):
            return [
                {"text": PDF_TEXT[0].decode(), "start": 0, "end": 0.75},
                {"text": PDF_TEXT[1].decode(), "start": 1, "end": 2},
            ]

        self.client = create_app({**self.config, "TRANSCRIBER": transcribe}).test_client()
        with patch("app._model_available", return_value=True):
            summary = self.add(
                file=(make_wave(), "lecture.wav"), slides=(make_pdf((PDF_TEXT[0], None, PDF_TEXT[1])), "deck.pdf"),
            )
        for _ in range(100):
            lecture = self.lecture(summary)
            if lecture["status"] != "processing":
                break
            time.sleep(0.01)
        self.assertEqual(lecture["status"], "ready")
        self.assertEqual(
            [(slide["start"], slide["method"]) for slide in lecture["slides"]],
            [(0, "matched"), (0.5, "estimated"), (1, "matched")],
        )
        self.assertEqual(lecture["slides"][1]["text"], "")
        prefix = f"/api/lectures/{lecture['id']}"
        with self.client.get(f"{prefix}/slides/2.png") as image:
            self.assertEqual(image.content_type, "image/png")
            self.assertTrue(image.data.startswith(b"\x89PNG\r\n\x1a\n"))
        bad_time = self.client.patch(f"{prefix}/slides/2", json={"start": 1.25}, headers=MUTATION)
        self.assertEqual(bad_time.status_code, 400)
        corrected = self.client.patch(f"{prefix}/slides/2", json={"start": 0.625}, headers=MUTATION)
        self.assertEqual(corrected.get_json()["slides"][1], {
            "page": 2, "method": "manual", "start": 0.625, "text": "",
        })
        locked = self.client.post(
            f"{prefix}/slides", data={"slides": (make_pdf(password="secret"), "locked.pdf")}, headers=MUTATION,
        )
        self.assertEqual(locked.status_code, 400)
        self.assertIn("Unlock", locked.get_json()["error"])
        self.assertEqual(self.lecture(summary)["slides"][1]["start"], 0.625)

        replacement = self.client.post(
            f"{prefix}/slides", data={"slides": (make_pdf((None,)), "deck.pdf")}, headers=MUTATION,
        )
        self.assertEqual(replacement.get_json()["slides"], [{"page": 1, "start": 0, "text": "", "method": "estimated"}])
        slide_folder = self.config["DATA_DIRECTORY"] / "slides"
        self.assertEqual(len(list(slide_folder.iterdir())), 1)
        self.assertEqual(self.client.get(f"{prefix}/slides/2.png").status_code, 404)
        self.assertEqual(self.client.delete(prefix, headers=MUTATION).status_code, 200)
        self.assertEqual(list(slide_folder.iterdir()), [])

    def test_question_merge_preserves_inference_time_edit_and_deduplicates(self):
        lecture = self.lecture(self.add(text="A polymer is a molecule made of repeating units."))
        base = lecture["cards"][0]
        new_card = {
            "id": "llm-first", "front": "How could repeating units build a longer molecule?",
            "back": "Connect more repeating units.", "source": base["source"],
            "quote": "made of repeating units", "origin": "local-llm", "verified": False,
        }

        def generate(segments, slides, language, count):
            self.assertEqual((segments, slides, language, count), (lecture["segments"], [], "vi", 2))
            self.update(lecture, base, front="A revised question?", back="Revised answer.")
            self.update(lecture, base, verified=True)
            return [new_card, {**new_card, "id": "llm-duplicate", "front": "A REVISED  QUESTION"}]

        url = f"/api/lectures/{lecture['id']}/questions"
        with patch("app.local_llm.available", return_value=True), patch("app.local_llm.generate_questions", generate):
            response = self.client.post(url, json={"language": "vi", "count": 2}, headers=MUTATION)
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertEqual(result["added"], 1)
        self.assertEqual(result["lecture"]["verifiedCount"], 1)
        self.assertEqual(result["lecture"]["cards"][0]["back"], "Revised answer.")
        self.assertEqual(result["lecture"]["cards"][1], new_card)
        self.assertEqual(self.client.post(url, json={"count": True}, headers=MUTATION).status_code, 400)

    def test_question_result_does_not_restore_deleted_lecture(self):
        lecture = self.add(text="A polymer is a molecule made of repeating units.")
        prefix = f"/api/lectures/{lecture['id']}"

        def generate(*_args):
            self.assertEqual(self.client.delete(prefix, headers=MUTATION).status_code, 200)
            return []

        with patch("app.local_llm.available", return_value=True), patch("app.local_llm.generate_questions", generate):
            self.assertEqual(self.client.post(f"{prefix}/questions", json={}, headers=MUTATION).status_code, 404)
        self.assertEqual(self.client.get(prefix).status_code, 404)

    @unittest.skipUnless(importlib.util.find_spec("av") and importlib.util.find_spec("numpy"), "requires PyAV")
    def test_decoded_audio_limit_is_enforced(self):
        source = self.directory / "lecture.wav"
        source.write_bytes(make_wave().getvalue())
        with patch("app.MAX_MEDIA_MINUTES", 0.01):
            with self.assertRaisesRegex(SourceError, "Split this recording"):
                _decode_media(source)

    @unittest.skipUnless(
        shutil.which("ffmpeg") and importlib.util.find_spec("av") and importlib.util.find_spec("numpy"),
        "requires FFmpeg and PyAV",
    )
    def test_delayed_video_audio_uses_media_timeline(self):
        source = self.directory / "delayed.mp4"
        subprocess.run([
            "ffmpeg", "-nostdin", "-v", "error",
            "-f", "lavfi", "-i", "color=s=32x32:r=2:d=7",
            "-itsoffset", "5", "-f", "lavfi", "-i", "sine=f=500:r=16000:d=1",
            "-c:v", "mpeg4", "-c:a", "aac", str(source),
        ], check=True)
        transcriber = Transcriber(self.directory)
        transcriber.model = SimpleNamespace(transcribe=lambda *_args, **_kwargs: ([
            SimpleNamespace(text="A catalyst speeds up a reaction.", start=0.2, end=0.6),
        ], None))
        segment = transcriber(source)[0]
        self.assertAlmostEqual(segment["start"], 5.2, delta=0.1)
        self.assertAlmostEqual(segment["end"], 5.6, delta=0.1)
