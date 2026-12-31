"""Local source extraction and evidence-linked study material."""

import html
import math
import re
from pathlib import Path

from pypdf import PdfReader


TEXT_EXTENSIONS = {".txt", ".md", ".markdown", ".srt", ".vtt"}
AUDIO_EXTENSIONS = {".aac", ".aif", ".aiff", ".flac", ".m4a", ".m4b", ".mp3", ".ogg", ".opus", ".wav", ".wma"}
VIDEO_EXTENSIONS = {".avi", ".m4v", ".mkv", ".mov", ".mp4", ".mpeg", ".mpg", ".webm", ".wmv"}
MAX_SOURCE_CHARACTERS = 2_000_000
MAX_STUDY_ITEMS = 24

CUE_TIME = re.compile(
    r"^\s*(?P<start>(?:\d+:)?\d{2}:\d{2}[,.]\d{3})\s+-->\s+"
    r"(?P<end>(?:\d+:)?\d{2}:\d{2}[,.]\d{3})(?:\s.*)?$",
)
DEFINITION = re.compile(
    r"^(?P<term>[\w][\w ()/’'+-]{1,78}?)"
    r"\s*(?:\s+(?P<verb>is defined as|refers to|means|is|được định nghĩa là|có nghĩa là|"
    r"được gọi là|là)\s+|\s*:\s+|\s+[—–]\s+)(?P<meaning>.+)$",
    re.IGNORECASE,
)
WORD = re.compile(r"[^\W\d_][\w’'-]*", re.UNICODE)
VIETNAMESE_MARKERS = re.compile(r"[ăâđêôơưạ-ỹ]|\b(?:là|của|và|một|được|trong)\b", re.IGNORECASE)
STOP_WORDS = set(
    "about actually after again also already always among another anybody anyone anything "
    "anyway apparently around basically because before being between both can come could "
    "definitely did does doing done during each either else enough even every everybody "
    "everyone everything exactly fairly first from further generally getting going gonna "
    "good got had has have having here however how indeed into just kind kinda know last "
    "let like look made make making many maybe might more most much must need neither never "
    "next nobody none nothing obviously often once one only other otherwise out over own "
    "part perhaps please pretty probably quite rather really right same says seeing seem "
    "seems should simply since somebody some somehow someone something sometimes somewhat "
    "still such sure take than thank that their theirs them themselves then there therefore "
    "these they thing things think this those though through together too totally truly "
    "under until upon used using usually very wanna want well went were what whatever when "
    "where wherever whether which whichever while who whoever whom whose why will with "
    "without would yeah yes yet you your yours yourself yourselves "
    "và một của được trong những các hoặc cũng chúng thì nhiều bằng không người "
    "nhưng rằng này nên khi vậy việc rất phải đang luôn rằng trước những sau "
    "bạn mình nữa mỗi với theo điều được tại rồi nào nếu thông".split()
)
TERMINAL_PUNCTUATION = re.compile(r'''[.!?。！？]["'”’)]*$''')
LINE_PREFIX = re.compile(r"^\s*(?:#{1,6}\s+|>\s+|[-*•]\s+|\d+[.)]\s+)")
OPENING_REMARK = re.compile(
    r"^(?:welcome (?:to|back)|thanks for|thank you for|today (?:we|I) (?:will|are going)|"
    r"chào mừng|cảm ơn|hôm nay chúng ta sẽ)\b", re.IGNORECASE,
)


class SourceError(ValueError):
    """An actionable problem with an imported source."""


def source_kind(extension):
    if extension == ".pdf":
        return "pdf"
    if extension in TEXT_EXTENSIONS:
        return "text"
    if extension in AUDIO_EXTENSIONS:
        return "audio"
    if extension in VIDEO_EXTENSIONS:
        return "video"
    raise SourceError("Choose a PDF, TXT, Markdown, SRT, VTT, audio or video file.")


def decode_text(content):
    encoding = "utf-16" if content.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    try:
        return content.decode(encoding)
    except UnicodeDecodeError as exc:
        raise SourceError("Save the text file with UTF-8 encoding and import it again.") from exc


def text_blocks(text, limit=680):
    """Keep paragraph boundaries and wrap long paragraphs at spaces."""
    for paragraph in re.split(r"\n\s*\n", text.replace("\x00", "").strip()):
        paragraph = re.sub(r"[^\S\n]+", " ", paragraph).strip()
        while len(paragraph) > limit:
            cut = max(paragraph.rfind(" ", 0, limit), paragraph.rfind("\n", 0, limit))
            if cut < limit // 2:
                cut = limit
            yield paragraph[:cut].strip()
            paragraph = paragraph[cut:].lstrip()
        if paragraph:
            yield paragraph


def text_segments(text):
    if len(text) > MAX_SOURCE_CHARACTERS:
        raise SourceError("This text is too long. Import a shorter excerpt.")
    return [{"text": block} for block in text_blocks(text)]


def time_seconds(timestamp):
    components = timestamp.replace(",", ".").split(":")
    return sum(float(value) * 60**index for index, value in enumerate(reversed(components)))


def subtitle_segments(text):
    segments = []
    normalized = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    for block in re.split(r"\n\s*\n", normalized):
        lines = block.splitlines()
        if lines and lines[0].startswith(("NOTE ", "STYLE", "REGION")):
            continue
        for index, line in enumerate(lines):
            match = CUE_TIME.fullmatch(line)
            if not match:
                continue
            start = time_seconds(match["start"])
            end = time_seconds(match["end"])
            words = " ".join(lines[index + 1 :])
            content = html.unescape(re.sub(r"<[^>]*>", "", words)).strip()
            if content and end > start:
                segments.append({"text": content, "start": start, "end": end})
            break
    if not segments:
        raise SourceError("No readable timestamped cues were found in this subtitle file.")
    return segments


def join_speech_fragments(segments):
    """Join nearby incomplete recognition cues while retaining their audio bounds."""
    merged = []
    for segment in segments:
        previous = merged[-1] if merged else None
        if (
            previous
            and not TERMINAL_PUNCTUATION.search(previous["text"])
            and previous["end"] <= segment["start"] <= previous["end"] + 1.25
            and segment["end"] - previous["start"] <= 30
            and len(previous["text"]) + len(segment["text"]) <= 399
        ):
            previous["text"] += " " + segment["text"]
            previous["end"] = segment["end"]
        else:
            merged.append(segment.copy())
    return merged


def pdf_segments(path):
    segments = []
    total = 0
    try:
        with path.open("rb") as file:
            reader = PdfReader(file)
            if reader.is_encrypted:
                raise SourceError("Unlock the PDF before importing it.")
            for number, page in enumerate(reader.pages, 1):
                content = page.extract_text() or ""
                total += len(content)
                if total > MAX_SOURCE_CHARACTERS:
                    raise SourceError("This PDF is too long. Import a shorter excerpt.")
                segments.extend({"text": block, "page": number} for block in text_blocks(content))
    except SourceError:
        raise
    except Exception as exc:
        raise SourceError("This PDF could not be read. Check that it opens and import it again.") from exc
    if not segments:
        raise SourceError("No selectable text was found. Import a PDF with a text layer.")
    return segments


def extract(path, extension, pasted_text):
    if extension == ".pdf":
        return pdf_segments(path)
    if pasted_text is None:
        if path.stat().st_size > MAX_SOURCE_CHARACTERS * 4:
            raise SourceError("This text file is too long. Import a shorter excerpt.")
        pasted_text = decode_text(path.read_bytes())
    if len(pasted_text) > MAX_SOURCE_CHARACTERS:
        raise SourceError("This text is too long. Import a shorter excerpt.")
    if extension in {".srt", ".vtt"}:
        return subtitle_segments(pasted_text)
    return text_segments(pasted_text.replace("\r\n", "\n").replace("\r", "\n"))


def clean_sentences(text):
    lines = []
    for raw_line in text.splitlines():
        line = LINE_PREFIX.sub("", raw_line).strip()
        if not line:
            continue
        if lines and line[0].islower() and not LINE_PREFIX.match(raw_line) and not TERMINAL_PUNCTUATION.search(lines[-1]):
            lines[-1] += " " + line
        else:
            lines.append(line)
    for line in lines:
        for part in re.split(r"(?<=[.!?。！？])\s+", line.strip()):
            sentence = re.sub(r"\s+", " ", part).strip(" `*")
            if (
                20 <= len(sentence) <= 400
                and 4 <= len(WORD.findall(sentence))
                and not OPENING_REMARK.match(sentence)
                and not sentence.endswith(("?", "？"))
            ):
                yield sentence


def definition_parts(sentence):
    match = DEFINITION.match(sentence)
    if match and len(WORD.findall(match["term"])) <= 9 and len(WORD.findall(match["meaning"])) >= 2:
        term = match["term"]
        if term.casefold() not in {"it", "this", "that", "there", "which", "đây", "đó", "nó"}:
            return term, match["meaning"].rstrip(".!?。！？")


def _blank_word(sentence):
    words = [
        match for match in WORD.finditer(sentence)
        if len(match[0]) >= 3 and match[0].casefold() not in STOP_WORDS
    ]
    if not words:
        return None
    return max(words, key=lambda match: len(match[0]))


def study_items(raw_segments):
    segments = [{"id": f"s{index}", **segment} for index, segment in enumerate(raw_segments, 1)]
    if not segments:
        raise SourceError("No text was found in this source.")
    candidates = []
    seen = set()
    for segment in segments:
        sentences = dict.fromkeys(clean_sentences(segment["text"]))
        sorted_sentences = sorted(sentences, key=lambda item: definition_parts(item) is None)
        for sentence in sorted_sentences[:3]:
            key = sentence.casefold().rstrip(".")
            if key not in seen:
                seen.add(key)
                candidates.append((segment["id"], sentence))
    if len(candidates) > MAX_STUDY_ITEMS:
        # Sample across the full lecture, including its last segment.
        step = (len(candidates) - 1) / (MAX_STUDY_ITEMS - 1)
        candidates = [candidates[round(index * step)] for index in range(MAX_STUDY_ITEMS)]

    notes, cards = [], []
    for index, (source, sentence) in enumerate(candidates, 1):
        definition = definition_parts(sentence)
        if definition:
            term, back = definition
            title = term
            if VIETNAMESE_MARKERS.search(sentence):
                front = f"Theo bài giảng, {term} là gì?"
            else:
                article, separator, noun = term.partition(" ")
                question_term = article.lower() + separator + noun if article.lower() in {"a", "an", "the"} else term
                front = f"How does the lecture define {question_term}?"
        else:
            title = " ".join(sentence.split()[:7]).rstrip(",.;:!?")
            blank = _blank_word(sentence)
            if not blank:
                notes.append({"title": title, "text": sentence, "source": source})
                continue
            back = blank[0]
            front = f"{sentence[:blank.start()]}____{sentence[blank.end():]}"
        notes.append({"title": title, "text": sentence, "source": source})
        cards.append({"id": f"c{index}", "front": front, "back": back, "source": source, "verified": False})

    if not notes:
        first = segments[0]
        title = "Source excerpt"
        notes.append({"title": title, "text": first["text"], "source": first["id"]})
    return {"segments": segments, "notes": notes, "cards": cards}


def source_label(segment):
    if "page" in segment:
        return f"Page {segment['page']}"
    if "start" in segment:
        seconds = math.floor(segment["start"])
        hours, remainder = divmod(seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        return f"{hours}:{minutes:02}:{seconds:02}" if hours else f"{minutes}:{seconds:02}"
    return f"Excerpt {segment['id'].removeprefix('s')}"
