# OpenStudy

**Turn lectures into flashcards you can check against the recording.**

**[Try the interactive demo](https://dylanduong-work.github.io/OpenStudy/)** · **[Download OpenStudy v0.1.0](https://github.com/dylanduong-work/OpenStudy/releases/download/v0.1.0/OpenStudy-v0.1.0.zip)** · [Release notes](https://github.com/dylanduong-work/OpenStudy/releases/tag/v0.1.0)

[![OpenStudy in 10 seconds. Slides follow the recording, a local AI drafts a question, the student checks the source and rates recall for the next review.](docs/openstudy.gif)](https://dylanduong-work.github.io/OpenStudy/)

[Watch the 39-second walkthrough](docs/openstudy.mp4) · [Desktop](docs/workspace.png) · [Mobile](docs/workspace-mobile.png) · [Tiếng Việt](docs/huong-dan.md) · [MIT license](LICENSE)

Forgot why an answer is right? Click the timestamp on a flashcard to replay the original explanation with the matching PDF slide. Edit the answer if needed, then mark **Answer matches source** to add it to spaced repetition or export it to Anki.

- **Follow the lecture.** Sync slides with audio or video. Jump from notes or flashcards to the exact passage.
- **Ask deeper questions.** Use optional local models to transcribe recordings with Whisper and draft application questions with Qwen.
- **Practice offline.** Rate your recall and let FSRS schedule your next review. Your recordings and study history stay on your computer.

OpenStudy runs in your browser with a local Python server. No account, API key or subscription required. The bundled lecture works without downloading AI models.

The [browser demo](https://dylanduong-work.github.io/OpenStudy/) lets you play a 41-second lesson, follow five slides and practice five cards without installing anything. Install the local app for your own files, AI features, saved FSRS schedules and Anki export.

## Start with the sample lecture

[Download the ZIP](https://github.com/dylanduong-work/OpenStudy/releases/download/v0.1.0/OpenStudy-v0.1.0.zip) and unpack it. With **Python 3.11 or newer**, open a terminal in the project folder and run

```sh
python3 start.py
```

On Windows, run `py start.py`. You can also double-click **OpenStudy.command** on macOS or **OpenStudy.cmd** on Windows. The first run installs the core dependencies in `.venv/` and opens [OpenStudy on this computer](http://127.0.0.1:8765). Leave the terminal open. Press Control-C to stop.

**Try one review before installing any models.**

1. In **How memory works**, play the recording or click the *Retrieval* slide to jump to the example.
2. Under **Flashcards**, choose **Show answer**. Compare the answer with the excerpt or use the timestamp to hear it.
3. Select **Answer matches source**. This confirms the evidence and adds the card to practice.
4. Open **Study due**. Try to recall the answer, reveal it, then rate your recall. The app saves the next review time locally.

Jump between **Slides**, **Notes** and **Flashcards** using the section bar. Marks on the waveform show where slides begin. The bar above the cards tracks how many answers you’ve checked against their sources. Use the theme button in the toolbar to switch between [light and dark modes](docs/workspace-dark.png). Your browser remembers the choice.

## Choose what to install

| What you want | Start command on macOS or Linux | First run |
| --- | --- | --- |
| Sample, text, subtitles, PDF, practice and export | `python3 start.py` | Core Python packages |
| Transcribe your recordings and sync slides | `python3 start.py --speech` | Speech dependencies and Whisper Tiny (~78 MB model) |
| Generate reasoning questions | `python3 start.py --questions` | llama.cpp and Qwen3 4B (~2.5 GB model) |
| Both optional features | `python3 start.py --all` | Both downloads above |

Stop any running OpenStudy server with Control-C, then run the chosen command once with internet access. The plain launcher reuses installed models on subsequent runs. Automatic installation of the question runtime targets Apple Silicon. [Other platforms need a local llama-completion executable](#local-reasoning-questions). On Windows replace `python3` with `py`. Use `--setup-only` to install without starting the app or `--no-browser` to start without opening a tab. Set `PORT` to change the port.

## Practice across lectures

<p align="center">
  <img src="docs/flashcard-mobile.png" alt="Checking a flashcard against its source" width="300">
  <img src="docs/practice.png" alt="Practicing recall with four FSRS ratings" width="300">
</p>

If you open **Study due** before checking any cards, choose **Check 5 cards** in the sample lecture to jump to the first question. The **source-checked** count tracks answers you’ve compared with their sources. Only rating a card in **Study due** schedules its next review.

**Study due** collects source-checked cards from the whole library. Due reviews come first, then new cards. [FSRS](https://github.com/open-spaced-repetition/py-fsrs) uses each card’s review history to calculate its next due time.

| Pick | When |
| --- | --- |
| Again | You missed the answer |
| Hard | You remembered it with difficulty |
| Good | You recalled it correctly |
| Easy | It came to mind immediately |

**Undo source check** pauses a card and preserves its schedule. Editing a card clears its source approval and starts its schedule over. Use **Export** for Markdown notes or an Anki deck of checked cards. The deck contains the study material. OpenStudy’s practice history stays in OpenStudy.

## Audio and video

The speech installer checks a pinned copy of [multilingual Whisper Tiny](https://huggingface.co/Systran/faster-whisper-tiny) against SHA-256 digests.

Install FFmpeg on your PATH to include short source clips in exported audio and video cards. Without it, cards still carry a timestamp and the source excerpt. The upload limit is 256 MiB per request. Audio and video are limited to 90 minutes.

Speech recognition runs on your CPU via faster-whisper. A longer recording can take several minutes. Names, formulas, accents and noisy recordings can produce incorrect transcripts. Check the audio before relying on an answer. Playback depends on browser codec support.

| Input | How to check a card |
| --- | --- |
| Audio or video | Seek to the transcribed passage |
| PDF with selectable text | Check the cited page and excerpt |
| SRT or WebVTT | Read the timestamped subtitle cue |
| TXT, Markdown or pasted text | Inspect the source paragraph |

## Sync a slide deck

Pick an audio or video file under **New lecture** and add a PDF under **Slides PDF**, or use **Attach slides** on an existing recording. Try [the five sample slides](demo/slides.pdf) on **How memory works**. New libraries already include them.

OpenStudy matches words in the transcript to page text in order. Click a page to seek, or scrub the recording to change pages. **Edit sync** saves the page start in seconds. Pages with too little evidence are marked *Estimated*. Check them manually, especially for scans, repeated slides, skipped sections and recordings in a different language from the deck. The timeline assumes one forward pass through the slides.

Use an unlocked PDF up to 32 MiB and 120 pages. Rendered images must fit within 96 MiB. Image-only slides can be displayed and timed manually. A standalone PDF needs selectable text to generate cards.

## What the app generates

OpenStudy extracts sentences from the original material. It looks for definitions in English and Vietnamese, then uses fill-in-the-blank questions for other passages. The default generator samples up to 24 passages across a lecture. Short or fragmented text can yield fewer cards. Marking a card as source-checked records your judgment that the source supports its answer.

### Local reasoning questions

On Apple Silicon, allow about 3 GB of free disk space and run

```sh
python3 start.py --questions
```

The installer uses curl, checks SHA-256 digests, and installs [llama.cpp b13852](https://github.com/ggml-org/llama.cpp/releases/tag/b13852) and [Qwen3-4B-Instruct-2507 Q4_K_M](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF) under `models/questions/`. On other platforms set `OPENSTUDY_LLM_BIN` to an absolute path to a compatible `llama-completion` before setup and when starting the app. Set `OPENSTUDY_LLM_MODEL` to supply your own compatible ChatML instruct GGUF. Other runtimes and models are untested.

Refresh the page, open **Generate deep questions**, choose the lecture language, English or Vietnamese, then request 1–5 cards. The model runs on demand. It samples up to 16 excerpts and uses up to five slides as context. It can miss topics or make mistakes. OpenStudy links each draft to an actual excerpt. Select **Answer matches source** after confirming the excerpt supports the reasoning. Only one batch runs at a time.

## Local storage

The server binds to the loopback interface. It is designed for a single user on a trusted computer. After setup, studying requires no network connection or API key. Sources, transcripts, schedules and edits are stored unencrypted in `.data/` by default. Set `OPENSTUDY_DATA` to change that location. Treat exported decks and notes as copies of your source material. Deleting a lecture does not remove files you already exported.

## Development

To preview the standalone demo with the core dependencies installed, run `python scripts/build_site.py` and then `python scripts/check_site.py --serve`. Visit [the local demo](http://127.0.0.1:8000/OpenStudy/). The preview serves only the built sample and supports audio seeking. With Playwright and Google Chrome installed, run `python scripts/check_site.py --channel chrome` to check the build at three viewport sizes.

Activate the project environment with `source .venv/bin/activate` on macOS or Linux, or `.venv\Scripts\activate.bat` in Windows Command Prompt.

```sh
python -m unittest discover -s tests -v
node --check static/app.js
```

For a real transcription-to-deck check, install the speech model and run `python scripts/check_media.py`. To run a disposable browser test in an existing Chrome installation, install `playwright` with pip and run `python scripts/check_browser.py --channel chrome`. Add `--media` for paired PDF and recording import, or `--questions` to exercise the local LLM in the browser. Both checks create disposable libraries. Add `--screenshot` to the browser test to refresh the light and dark workspace, mobile card and practice screenshots in `docs/`.

To record the captioned walkthrough, install Chrome, FFmpeg, Playwright and both optional models. Install the matching Playwright video encoder with `python -m playwright install ffmpeg`. Run `python scripts/record_demo.py`. It uses only the bundled sample in a temporary library and shortens the inference wait. Generated questions can vary between runs.

The frontend is plain JavaScript and CSS, served directly by Flask. Node is only needed for the optional syntax check. Model files and private study data are excluded from Git.

[MIT license](LICENSE) · Third-party packages and models retain their own licenses.
