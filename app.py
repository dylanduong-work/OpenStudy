"""OpenStudy's local HTTP API and private lecture library."""

import hashlib
import html
import importlib.util
import io
import itertools
import json
import math
import os
import re
import shutil
import sqlite3
import subprocess
import tempfile
import time
import unicodedata
import zipfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote
from uuid import uuid4

import genanki
from flask import Flask, abort, g, jsonify, request, send_file
from werkzeug.exceptions import HTTPException

import local_llm
import practice
from engine import SourceError, extract, join_speech_fragments, source_kind, source_label, study_items
from slides import align_slides, render_deck

ROOT = Path(__file__).resolve().parent
MODEL_FILES = ("model.bin", "config.json", "tokenizer.json")
MEDIA = {"audio", "video"}
MEDIA_FORMATS = "aac,aiff,asf,avi,flac,matroska,webm,mov,mp4,m4a,3gp,3g2,mj2,mp3,mpeg,mpegts,ogg,wav"
MEDIA_OPTIONS = {"format_whitelist": MEDIA_FORMATS, "protocol_whitelist": "file,pipe"}
MEDIA_SAMPLE_RATE = 16_000
MAX_MEDIA_MINUTES = 90
EMPTY = {"segments": [], "notes": [], "cards": []}
DECK_MODEL = genanki.Model(
    1717026879,
    "OpenStudy evidence card",
    fields=[{"name": name} for name in ("Front", "Back", "Evidence", "Audio")],
    templates=[{
        "name": "Study card",
        "qfmt": "{{Front}}",
        "afmt": "{{FrontSide}}<hr id=answer>{{Back}}<p class=evidence>{{Evidence}}</p>{{Audio}}",
    }],
    css=".card { font: 20px system-ui, sans-serif; text-align: center; } "
        ".evidence { font-size: 0.85em; color: #666; }",
)


def _connect(directory):
    db = sqlite3.connect(directory / "library.sqlite3", timeout=15)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def _initialize(directory, demo_directory):
    (directory / "library.sqlite3").touch(mode=0o600, exist_ok=True)
    with closing(_connect(directory)) as db, db:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("BEGIN IMMEDIATE")
        db.execute("""
            CREATE TABLE IF NOT EXISTS lectures (
                id TEXT PRIMARY KEY, title TEXT NOT NULL, kind TEXT NOT NULL,
                status TEXT NOT NULL, error TEXT NOT NULL, created TEXT NOT NULL,
                extension TEXT NOT NULL, filename TEXT NOT NULL, details TEXT NOT NULL,
                card_count INTEGER NOT NULL, verified_count INTEGER NOT NULL
            )
        """)
        db.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY)")
        practice.initialize(db)
        interrupted = "Transcription was interrupted. Import the source again."
        db.execute("UPDATE lectures SET status = 'error', error = ? WHERE status = 'processing'", (interrupted,))
        first_open = db.execute("INSERT OR IGNORE INTO settings VALUES ('initialized')").rowcount
        if first_open and demo_directory:
            _seed_demo(db, directory, Path(demo_directory))


def _seed_demo(db, directory, demo_directory):
    metadata = demo_directory / "lecture.json"
    recording = demo_directory / "lecture.mp3"
    if not (metadata.is_file() and recording.is_file()):
        return
    demo = json.loads(metadata.read_text(encoding="utf-8"))
    details = {key: demo[key] for key in EMPTY}
    for card in details["cards"]:
        card["verified"] = False
    shutil.copyfile(recording, directory / "sources" / "demo.mp3")
    deck = demo_directory / "slides.pdf"
    if deck.is_file():
        with deck.open("rb") as stream:
            pages, asset = _new_slide_deck(directory, stream)
        details["_slideAsset"] = asset
        details["_mediaDuration"] = _media_duration(recording, details["segments"])
        details["slides"] = align_slides(pages, details["segments"], details["_mediaDuration"])
    _insert(
        db, "demo", demo["title"], "audio", "ready", "",
        demo.get("created") or _now(), ".mp3", "lecture.mp3", details,
    )


def _insert(db, lecture_id, title, kind, status, error, created, extension, filename, details):
    db.execute(
        "INSERT INTO lectures VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            lecture_id, title, kind, status, error, created, extension, filename,
            json.dumps(details, ensure_ascii=False), len(details["cards"]), 0,
        ),
    )


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _summary(row):
    result = {key: row[key] for key in ("id", "title", "kind", "status", "error", "created")}
    result["cardCount"] = row["card_count"]
    result["verifiedCount"] = row["verified_count"]
    return result


def _detail(row):
    details = json.loads(row["details"])
    return {**_summary(row), **{key: value for key, value in details.items() if not key.startswith("_")}}


def _new_slide_deck(directory, stream):
    target = Path(tempfile.mkdtemp(prefix="deck-", dir=directory / "slides"))
    try:
        return render_deck(stream, target), target.name
    except Exception:
        shutil.rmtree(target)
        raise


def _remove_slide_deck(directory, asset):
    if asset:
        shutil.rmtree(directory / "slides" / asset, ignore_errors=True)


def _media_duration(source, segments):
    transcript_end = max((item.get("end", item.get("start", 0)) for item in segments), default=0)
    try:
        import av
    except ImportError:
        return round(transcript_end, 3)

    try:
        with source.open("rb") as stream, av.open(stream, mode="r", options=MEDIA_OPTIONS) as media:
            if media.duration is not None:
                seconds = media.duration / av.time_base
                if math.isfinite(seconds) and seconds <= MAX_MEDIA_MINUTES * 60:
                    return round(max(transcript_end, seconds), 3)
    except (av.error.FFmpegError, OSError, ValueError):
        pass
    return round(transcript_end, 3)


def _model_available(directory):
    return (
        importlib.util.find_spec("faster_whisper") is not None
        and all((directory / file).is_file() for file in MODEL_FILES)
    )


class Transcriber:
    def __init__(self, model_directory):
        self.directory = model_directory
        self.model = None

    def __call__(self, source):
        if self.model is None:
            import onnxruntime
            from faster_whisper import WhisperModel

            disable_telemetry = getattr(onnxruntime, "disable_telemetry_events", None)
            if disable_telemetry:
                disable_telemetry()
            self.model = WhisperModel(
                str(self.directory), device="cpu", compute_type="int8", local_files_only=True,
            )
        audio, start_offset = _decode_media(source)
        segments, _ = self.model.transcribe(audio, beam_size=3, vad_filter=True)
        return join_speech_fragments([
            {
                "text": segment.text.strip(),
                "start": segment.start + start_offset,
                "end": segment.end + start_offset,
            }
            for segment in segments if segment.text.strip()
        ])


def _decode_media(source):
    import av
    import numpy as np

    # Read only local media formats, excluding playlists and network protocols.
    resampler = av.AudioResampler(format="s16", layout="mono", rate=MEDIA_SAMPLE_RATE)
    samples = io.BytesIO()
    max_samples = MAX_MEDIA_MINUTES * 60 * MEDIA_SAMPLE_RATE
    sample_count = 0
    start_offset = None
    with source.open("rb") as stream, av.open(stream, mode="r", options=MEDIA_OPTIONS) as container:
        if not container.streams.audio:
            raise SourceError("No audio track was found in this media file.")
        track = container.streams.audio[0]
        for frame in itertools.chain(container.decode(audio=0), [None]):
            if frame is not None:
                if start_offset is None:
                    first_time = frame.time
                    if first_time is None and track.start_time is not None:
                        first_time = float(track.start_time * track.time_base)
                    start_offset = 0.0
                    if first_time is not None and container.start_time is not None:
                        start_offset = max(0.0, first_time - container.start_time / av.time_base)
                frame.pts = None
            elif start_offset is None:
                break
            for converted in resampler.resample(frame):
                sample_count += converted.samples
                if round(start_offset * MEDIA_SAMPLE_RATE) + sample_count > max_samples:
                    raise SourceError(f"Split this recording into parts of up to {MAX_MEDIA_MINUTES} minutes.")
                samples.write(converted.to_ndarray())
    if not sample_count:
        raise SourceError("No readable audio was found in this media file.")
    audio = np.frombuffer(samples.getbuffer(), dtype=np.int16).astype(np.float32)
    audio /= 32768
    return audio, start_offset


def _finish_media(app, lecture_id, source, transcriber):
    directory = app.config["DATA_DIRECTORY"]
    with closing(_connect(directory)) as db, db:
        row = db.execute("SELECT status, details FROM lectures WHERE id = ?", (lecture_id,)).fetchone()
        if row is None or row["status"] != "processing":
            return
        pending = json.loads(row["details"])
        pending_pages = pending.pop("_slidePages", None)
        try:
            details = {**pending, **study_items(transcriber(source))}
            details["_mediaDuration"] = _media_duration(source, details["segments"])
            if pending_pages is not None:
                details["slides"] = align_slides(pending_pages, details["segments"], details["_mediaDuration"])
            error = ""
            status = "ready"
        except SourceError as exc:
            details = pending
            error = str(exc)
            status = "error"
        except Exception:
            app.logger.exception("Transcription failed for %s", lecture_id)
            details = pending
            error = "Transcription failed. Check the media file and local speech model."
            status = "error"
        db.execute(
            """
            UPDATE lectures SET details = ?, card_count = ?, status = ?, error = ?
            WHERE id = ? AND status = 'processing'
            """,
            (json.dumps(details, ensure_ascii=False), len(details["cards"]), status, error, lecture_id),
        )


def _anki_html(value):
    plain_text = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", value)
    escaped = html.escape(plain_text).replace("\n", "<br>")
    return re.sub(r"\[(?=sound:)", "&#91;", escaped, flags=re.IGNORECASE)


def _audio_clip(media, segment, target):
    ffmpeg = shutil.which("ffmpeg")
    if not (ffmpeg and media and media.is_file() and "start" in segment and "end" in segment):
        return False
    start = segment["start"]
    duration = segment["end"] - start
    if not (0 <= start and 0 < duration <= 60):
        return False
    try:
        subprocess.run(
            [
                ffmpeg, "-nostdin", "-v", "error",
                "-protocol_whitelist", MEDIA_OPTIONS["protocol_whitelist"],
                "-format_whitelist", MEDIA_OPTIONS["format_whitelist"],
                "-ss", str(start), "-i", str(media), "-t", str(duration), "-map", "0:a:0",
                "-ac", "1", "-b:a", "64k", str(target),
            ],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return target.is_file() and target.stat().st_size > 0


def _anki_export(row, details, media):
    # Stable IDs keep cards identifiable across repeat exports of the same lecture.
    identity = hashlib.sha256(row["id"].encode()).digest()
    deck = genanki.Deck(int.from_bytes(identity[:4], "big") + 1_000_000_000, row["title"].replace("::", " · "))
    source_map = {segment["id"]: segment for segment in details["segments"]}
    with tempfile.TemporaryDirectory(prefix="openstudy-") as folder:
        folder = Path(folder)
        clips = {}
        for card in details["cards"]:
            if not card["verified"]:
                continue
            segment = source_map[card["source"]]
            if segment["id"] not in clips:
                segment_id = hashlib.sha256(segment["id"].encode()).hexdigest()[:16]
                clip = folder / f"openstudy-{row['id']}-{segment_id}.mp3"
                clips[segment["id"]] = clip if _audio_clip(media, segment, clip) else None
            clip = clips[segment["id"]]
            evidence = f"{row['title']} · {source_label(segment)}\n{segment['text']}"
            deck.add_note(
                genanki.Note(
                    model=DECK_MODEL,
                    fields=[
                        _anki_html(card["front"]), _anki_html(card["back"]), _anki_html(evidence),
                        f"[sound:{clip.name}]" if clip else "",
                    ],
                    guid=genanki.guid_for(row["id"], card["id"]),
                )
            )
        collection = folder / "collection.anki2"
        timestamp = time.time()
        package = genanki.Package(deck)
        # genanki's write_to_file leaves its temporary SQLite file behind.
        with closing(sqlite3.connect(collection)) as db, db:
            package.write_to_db(db.cursor(), timestamp, itertools.count(int(timestamp * 1000)))
        package_bytes = io.BytesIO()
        with zipfile.ZipFile(package_bytes, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.write(collection, collection.name)
            media_files = [clip for clip in clips.values() if clip]
            archive.writestr("media", json.dumps({index: clip.name for index, clip in enumerate(media_files)}))
            for index, clip in enumerate(media_files):
                archive.write(clip, str(index))
        package_bytes.seek(0)
        return package_bytes


def _markdown(value):
    return re.sub(r"([\\`*_{}\[\]()#+.!|>~-])", r"\\\1", html.escape(value, quote=False))


def _notes_markdown(row, details):
    segment_map = {segment["id"]: segment for segment in details["segments"]}
    parts = [f"# {_markdown(row['title'])}", ""]
    for note in details["notes"]:
        source = source_label(segment_map[note["source"]])
        parts.extend([
            f"## {_markdown(note['title'])}", "", _markdown(note["text"]), "",
            f"*Source: {_markdown(source)}*", "",
        ])
    return "\n".join(parts) + "\n"


def _download_title(title, extension):
    basename = re.sub(r"[^\w -]", "_", title).strip(" _")[:100] or "openstudy"
    return f"{basename}{extension}"


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        DATA_DIRECTORY=os.environ.get("OPENSTUDY_DATA") or ROOT / ".data",
        MODEL_DIRECTORY=os.environ.get("OPENSTUDY_MODEL") or ROOT / "models" / "tiny",
        DEMO_DIRECTORY=ROOT / "demo",
        MAX_CONTENT_LENGTH=256 * 1024 * 1024,
        MAX_FORM_MEMORY_SIZE=2_100_000,
        MAX_FORM_PARTS=10,
        TRUSTED_HOSTS=["localhost", "127.0.0.1", "[::1]"],
    )
    if config:
        app.config.update(config)
    directory = Path(app.config["DATA_DIRECTORY"]).expanduser().resolve()
    model_directory = Path(app.config["MODEL_DIRECTORY"]).expanduser().resolve()
    app.config["DATA_DIRECTORY"] = directory
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    (directory / "sources").mkdir(exist_ok=True, mode=0o700)
    (directory / "slides").mkdir(exist_ok=True, mode=0o700)
    _initialize(directory, app.config["DEMO_DIRECTORY"])
    worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="openstudy-transcribe")
    transcriber = app.config.get("TRANSCRIBER") or Transcriber(model_directory)

    def db():
        if "db" not in g:
            g.db = _connect(directory)
        return g.db

    def get_lecture(lecture_id):
        row = db().execute("SELECT * FROM lectures WHERE id = ?", (lecture_id,)).fetchone()
        if row is None:
            abort(404, description="Lecture not found.")
        return row

    def source_path(lecture_id, extension):
        return directory / "sources" / f"{lecture_id}{extension}"

    def read_slide_upload(upload):
        if Path(upload.filename).suffix.lower() != ".pdf":
            abort(415, description="Choose a PDF for the slides.")
        try:
            return _new_slide_deck(directory, upload.stream)
        except SourceError as exc:
            abort(400, description=str(exc))

    @app.teardown_appcontext
    def close_db(_error):
        connection = g.pop("db", None)
        if connection is not None:
            connection.close()

    @app.errorhandler(HTTPException)
    def http_error(error):
        if request.path.startswith("/api/"):
            return jsonify(error=error.description), error.code
        return error

    @app.before_request
    def protect_mutations():
        if request.path.startswith("/api/") and request.method in {"POST", "PATCH", "DELETE"}:
            if request.headers.get("X-OpenStudy") != "1":
                abort(403, description="OpenStudy requests must come from the local app.")
            origin = request.headers.get("Origin")
            if origin and origin != request.host_url.rstrip("/"):
                abort(403, description="OpenStudy requests must come from the local app.")

    @app.after_request
    def private_api(response):
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = "frame-ancestors 'self'"
        return response

    @app.get("/")
    def index():
        return app.send_static_file("index.html")

    @app.get("/api/status")
    def status():
        return jsonify(transcription=_model_available(model_directory), llm=local_llm.available())

    @app.get("/api/lectures")
    def list_lectures():
        rows = db().execute(
            """SELECT id, title, kind, status, error, created, card_count, verified_count
               FROM lectures ORDER BY created DESC, id DESC"""
        )
        return jsonify([_summary(row) for row in rows])

    @app.post("/api/lectures")
    def add_lecture():
        upload = request.files.get("file")
        slide_upload = request.files.get("slides")
        pasted_text = request.form.get("text")
        has_file = bool(upload and upload.filename)
        if has_file == bool(pasted_text and pasted_text.strip()):
            abort(400, description="Attach one file or paste lecture text.")
        filename = re.split(r"[/\\]", upload.filename)[-1] if has_file else "Pasted lecture.txt"
        filename = re.sub(r"[\x00-\x1f\x7f]", "", filename)
        extension = Path(filename).suffix.lower()
        try:
            kind = source_kind(extension)
        except SourceError as exc:
            abort(415, description=str(exc))
        if slide_upload and kind not in MEDIA:
            abort(400, description="Attach slide PDFs to an audio or video lecture.")
        if kind in MEDIA and not _model_available(model_directory):
            abort(503, description="Install the optional local speech model to import audio or video.")
        title = " ".join(request.form.get("title", "").split()) or Path(filename).stem
        title = title[:200] or "Untitled lecture"
        lecture_id = uuid4().hex
        stored_file = source_path(lecture_id, extension)
        created = _now()
        details, error = EMPTY, ""
        asset = None
        try:
            if slide_upload:
                pages, asset = read_slide_upload(slide_upload)
                details = {**EMPTY, "_slidePages": pages, "_slideAsset": asset}
            if has_file:
                upload.save(stored_file)
            else:
                stored_file.write_text(pasted_text, encoding="utf-8")
            if kind in MEDIA:
                state = "processing"
            else:
                try:
                    details = study_items(extract(stored_file, extension, None if has_file else pasted_text))
                    state = "ready"
                except SourceError as exc:
                    state, error = "error", str(exc)
            with db() as connection:
                _insert(connection, lecture_id, title, kind, state, error, created, extension, filename, details)
        except Exception:
            stored_file.unlink(missing_ok=True)
            _remove_slide_deck(directory, asset)
            raise
        result = _summary(get_lecture(lecture_id))
        if state == "processing":
            worker.submit(_finish_media, app, lecture_id, stored_file, transcriber)
        return jsonify(result), 201

    @app.get("/api/lectures/<lecture_id>")
    def lecture(lecture_id):
        return jsonify(_detail(get_lecture(lecture_id)))

    def require_ready(row):
        if row["status"] != "ready":
            abort(409, description="Wait for the lecture to be ready.")

    def require_media(row):
        require_ready(row)
        if row["kind"] not in MEDIA:
            abort(409, description="Slide synchronization requires audio or video.")

    def write_details(connection, lecture_id, details):
        connection.execute(
            "UPDATE lectures SET details = ?, card_count = ? WHERE id = ?",
            (json.dumps(details, ensure_ascii=False), len(details["cards"]), lecture_id),
        )

    @app.post("/api/lectures/<lecture_id>/questions")
    def add_questions(lecture_id):
        options = request.get_json(silent=True) if request.content_length else {}
        if not isinstance(options, dict) or set(options) - {"language", "count"}:
            abort(400, description="Provide a language and question count.")
        language, count = options.get("language", "auto"), options.get("count", 3)
        if language not in ("auto", "en", "vi") or type(count) is not int or not 1 <= count <= 5:
            abort(400, description="Choose auto, en or vi and a question count from 1 to 5.")
        row = get_lecture(lecture_id)
        require_ready(row)
        if not local_llm.available():
            abort(503, description="Set up the optional local question model first.")
        details = json.loads(row["details"])
        try:
            cards = local_llm.generate_questions(details["segments"], details.get("slides", []), language, count)
        except local_llm.QuestionError as exc:
            abort(exc.status_code, description=str(exc))

        def front_key(card):
            return " ".join(unicodedata.normalize("NFKC", card["front"]).casefold().split()).rstrip("?.!")

        with db() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = get_lecture(lecture_id)
            require_ready(row)
            details = json.loads(row["details"])
            used_fronts = {front_key(card) for card in details["cards"]}
            used_ids = {card["id"] for card in details["cards"]}
            added = 0
            for card in cards:
                key = front_key(card)
                if key in used_fronts or card["id"] in used_ids:
                    continue
                details["cards"].append(card)
                used_fronts.add(key)
                used_ids.add(card["id"])
                added += 1
            if added:
                write_details(connection, lecture_id, details)
            result = _detail(get_lecture(lecture_id))
        return jsonify(lecture=result, added=added)

    @app.post("/api/lectures/<lecture_id>/slides")
    def attach_slides(lecture_id):
        row = get_lecture(lecture_id)
        require_media(row)
        upload = request.files.get("slides")
        if not upload:
            abort(400, description="Attach a slide PDF.")
        pages, asset = read_slide_upload(upload)
        try:
            snapshot = json.loads(row["details"])
            duration = snapshot.get("_mediaDuration")
            if duration is None:
                duration = _media_duration(source_path(lecture_id, row["extension"]), snapshot["segments"])
            timeline = align_slides(pages, snapshot["segments"], duration)
            with db() as connection:
                connection.execute("BEGIN IMMEDIATE")
                row = get_lecture(lecture_id)
                require_media(row)
                details = json.loads(row["details"])
                previous = details.get("_slideAsset")
                details.update(slides=timeline, _slideAsset=asset, _mediaDuration=duration)
                write_details(connection, lecture_id, details)
                result = _detail(get_lecture(lecture_id))
        except Exception:
            _remove_slide_deck(directory, asset)
            raise
        _remove_slide_deck(directory, previous)
        return jsonify(result)

    @app.patch("/api/lectures/<lecture_id>/slides/<int:page>")
    def retime_slide(lecture_id, page):
        patch = request.get_json(silent=True)
        start = patch.get("start") if isinstance(patch, dict) and set(patch) == {"start"} else None
        if type(start) not in (int, float) or not 0 <= start <= MAX_MEDIA_MINUTES * 60:
            abort(400, description="Provide a valid start time in seconds.")
        with db() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = get_lecture(lecture_id)
            require_media(row)
            details = json.loads(row["details"])
            timeline = details.get("slides", [])
            if not 1 <= page <= len(timeline):
                abort(404, description="Slide not found.")
            minimum = timeline[page - 2]["start"] if page > 1 else 0
            maximum = timeline[page]["start"] if page < len(timeline) else details["_mediaDuration"]
            if not minimum <= start <= maximum:
                abort(400, description=f"Choose a start time between {minimum:g} and {maximum:g} seconds.")
            timeline[page - 1].update(start=round(start, 3), method="manual")
            write_details(connection, lecture_id, details)
            result = _detail(get_lecture(lecture_id))
        return jsonify(result)

    @app.get("/api/lectures/<lecture_id>/slides/<int:page>.png")
    def slide_image(lecture_id, page):
        details = json.loads(get_lecture(lecture_id)["details"])
        if not 1 <= page <= len(details.get("slides", [])):
            abort(404, description="Slide not found.")
        image = directory / "slides" / details["_slideAsset"] / f"{page}.png"
        try:
            return send_file(image, mimetype="image/png")
        except FileNotFoundError:
            abort(404, description="Slide image not found.")

    @app.get("/api/lectures/<lecture_id>/file")
    def lecture_file(lecture_id):
        row = get_lecture(lecture_id)
        file = source_path(lecture_id, row["extension"])
        if row["kind"] == "text" or not file.is_file():
            abort(404, description="Source file not found.")
        return send_file(file, download_name=row["filename"], conditional=True)

    @app.get("/api/reviews")
    def reviews():
        token = request.headers.get("X-Practice-Card", "")
        current_token = token if re.fullmatch(r"[0-9a-f]{32}", token) else None
        with db() as connection:
            connection.execute("BEGIN")
            result = practice.queue(connection, datetime.now(timezone.utc), current_token=current_token)
        return jsonify(result)

    @app.post("/api/lectures/<lecture_id>/cards/<card_id>/review")
    def review_card(lecture_id, card_id):
        review = request.get_json(silent=True)
        if not isinstance(review, dict) or set(review) != {"rating", "token"}:
            abort(400, description="Provide a rating and card token.")
        rating, token = review["rating"], review["token"]
        if type(rating) is not int or not 1 <= rating <= 4 or not isinstance(token, str) or not token:
            abort(400, description="Choose a rating from 1 to 4 and provide a card token.")

        with db() as connection:
            connection.execute("BEGIN IMMEDIATE")
            now = datetime.now(timezone.utc)
            due = practice.rate(connection, lecture_id, card_id, rating, token, now)
            if due is None:
                abort(409, description="This card changed or is no longer due. Refresh the study queue.")
            result = practice.queue(connection, now)
        return jsonify(**result, ratedDue=due)

    @app.patch("/api/lectures/<lecture_id>/cards/<card_id>")
    def update_card(lecture_id, card_id):
        patch = request.get_json(silent=True)
        if not isinstance(patch, dict):
            abort(400, description="Provide a card edit or verification status.")
        revision = None
        if set(patch) == {"front", "back"}:
            for side in ("front", "back"):
                if not isinstance(patch[side], str) or not 1 <= len(patch[side].strip()) <= 4000:
                    abort(400, description="Both sides must contain between 1 and 4,000 characters.")
            updates = {"front": patch["front"].strip(), "back": patch["back"].strip(), "verified": False}
        elif set(patch) <= {"verified", "revision"} and isinstance(patch.get("verified"), bool):
            updates = {"verified": patch["verified"]}
            revision_header = request.headers.get("X-Card-Revision")
            if patch["verified"] and ("revision" in patch or revision_header is not None):
                revision = patch.get("revision")
                if revision_header is not None:
                    try:
                        revision = json.loads(unquote(revision_header, errors="strict"))
                    except ValueError:
                        abort(400, description="The card revision is invalid.")
                if not (
                    isinstance(revision, list) and len(revision) == 2
                    and all(isinstance(value, str) for value in revision)
                ):
                    abort(400, description="The card revision is invalid.")
        else:
            abort(400, description="Send both card sides or a verification status.")

        with db() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = get_lecture(lecture_id)
            details = json.loads(row["details"])
            card = next((card for card in details["cards"] if card["id"] == card_id), None)
            if card is None:
                abort(404, description="Card not found.")
            if revision is not None and revision != [card["front"], card["back"]]:
                abort(409, description="This card changed. Review the updated card before verifying it.")
            edited = "front" in updates
            if edited or card["verified"] != updates["verified"]:
                practice.card_changed(connection, lecture_id, card_id, edited=edited)
            card.update(updates)
            connection.execute(
                "UPDATE lectures SET details = ?, verified_count = ? WHERE id = ?",
                (json.dumps(details, ensure_ascii=False), sum(card["verified"] for card in details["cards"]), lecture_id),
            )
        return jsonify(card)

    @app.delete("/api/lectures/<lecture_id>")
    def delete_lecture(lecture_id):
        with db() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = get_lecture(lecture_id)
            source_path(lecture_id, row["extension"]).unlink(missing_ok=True)
            connection.execute("DELETE FROM lectures WHERE id = ?", (lecture_id,))
        _remove_slide_deck(directory, json.loads(row["details"]).get("_slideAsset"))
        return jsonify(ok=True)

    @app.get("/api/lectures/<lecture_id>/export.apkg")
    def export_anki(lecture_id):
        row = get_lecture(lecture_id)
        if not row["verified_count"]:
            abort(409, description="Verify at least one card before exporting to Anki.")
        media = source_path(lecture_id, row["extension"]) if row["kind"] in MEDIA else None
        package = _anki_export(row, json.loads(row["details"]), media)
        return send_file(
            package, mimetype="application/octet-stream", as_attachment=True,
            download_name=_download_title(row["title"], ".apkg"),
        )

    @app.get("/api/lectures/<lecture_id>/export.md")
    def export_notes(lecture_id):
        row = get_lecture(lecture_id)
        if row["status"] != "ready":
            abort(409, description="Notes are not available for this lecture yet.")
        content = _notes_markdown(row, json.loads(row["details"]))
        return send_file(
            io.BytesIO(content.encode("utf-8")), mimetype="text/markdown", as_attachment=True,
            download_name=_download_title(row["title"], ".md"),
        )

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=int(os.environ.get("PORT", "8765")), debug=False)
