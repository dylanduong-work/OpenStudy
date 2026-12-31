"""Build the GitHub Pages demo into dist/site using the bundled lesson."""

import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
OUTPUT = DIST / "site"
STATIC_FILES = (
    "site/index.html",
    "site/demo.css",
    "site/demo.js",
    "site/waveform.svg",
    "demo/lecture.json",
    "demo/lecture.mp3",
    "static/mark.svg",
    "docs/social-preview.png",
)
SLIDE_COUNT = 5
OUTPUT_FILES = {Path(name).name for name in STATIC_FILES} | {
    ".nojekyll",
    *(f"{page}.png" for page in range(1, SLIDE_COUNT + 1)),
}


def build():
    sys.path.insert(0, str(ROOT))
    from slides import render_deck

    if DIST.is_symlink() or OUTPUT.is_symlink():
        raise ValueError("The Pages build path must not contain a symbolic link.")
    DIST.mkdir(exist_ok=True)
    if OUTPUT.exists():
        for entry in OUTPUT.iterdir():
            if entry.name not in OUTPUT_FILES or entry.is_symlink() or not entry.is_file():
                raise ValueError(f"Unexpected entry in the Pages build directory: {entry}")

    with TemporaryDirectory(prefix=".site-", dir=DIST) as directory:
        staging = Path(directory)
        for name in STATIC_FILES:
            source = ROOT / name
            if source.stat().st_size == 0:
                raise ValueError(f"Empty Pages input: {source}")
            shutil.copyfile(source, staging / source.name)

        lesson = json.loads((staging / "lecture.json").read_text(encoding="utf-8"))
        with (ROOT / "demo/slides.pdf").open("rb") as deck:
            pages = render_deck(deck, staging)
        if len(pages) != SLIDE_COUNT or len(lesson["segments"]) != SLIDE_COUNT:
            raise ValueError(f"Expected {SLIDE_COUNT} demo slides and transcript segments.")

        (staging / ".nojekyll").touch()
        if {entry.name for entry in staging.iterdir()} != OUTPUT_FILES:
            raise ValueError("The Pages build did not produce the expected files.")

        OUTPUT.mkdir(exist_ok=True)
        for entry in staging.iterdir():
            entry.replace(OUTPUT / entry.name)

    print(f"Built {len(OUTPUT_FILES)} files in {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    build()
