"""Render private slide decks and align their text to a lecture timeline."""

import math
import re
import unicodedata
from collections import Counter
from threading import Lock

import pypdfium2 as pdfium

from engine import SourceError, STOP_WORDS

MAX_PDF_BYTES = 32 * 1024 * 1024
MAX_PAGES = 120
MAX_PAGE_SIDE = 1200
MAX_PAGE_TEXT = 12_000
MAX_RENDER_BYTES = 96 * 1024 * 1024
PDFIUM_LOCK = Lock()
NON_TEXT = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")
WORDS = re.compile(r"[^\W\d_]{3,}", re.UNICODE)
SENTENCE = re.compile(r"(?:^|(?<=[.!?。！？]))\s*([^.!?。！？]+)")


def render_deck(stream, target):
    """Return ordered page text and create one bounded PNG per page."""
    data = stream.read(MAX_PDF_BYTES + 1)
    if len(data) > MAX_PDF_BYTES:
        raise SourceError("Choose a slide PDF up to 32 MB.")
    if b"%PDF-" not in data[:1024]:
        raise SourceError("Choose a valid PDF for the slides.")
    try:
        with PDFIUM_LOCK, pdfium.PdfDocument(data) as document:
            if pdfium.raw.FPDF_GetSecurityHandlerRevision(document) != -1:
                raise SourceError("Unlock the slide PDF before attaching it.")
            if not 1 <= len(document) <= MAX_PAGES:
                raise SourceError(f"Choose a slide PDF with 1 to {MAX_PAGES} pages.")
            pages = []
            rendered_bytes = 0
            for index in range(len(document)):
                page = document[index]
                try:
                    image_path = target / f"{index + 1}.png"
                    pages.append(_render_page(page, image_path))
                    rendered_bytes += image_path.stat().st_size
                    if rendered_bytes > MAX_RENDER_BYTES:
                        raise SourceError("The rendered slides are too large. Attach a shorter deck.")
                finally:
                    page.close()
            return pages
    except pdfium.PdfiumError as exc:
        if exc.err_code == pdfium.raw.FPDF_ERR_PASSWORD:
            raise SourceError("Unlock the slide PDF before attaching it.") from exc
        raise SourceError("The slide PDF could not be read. Check that it opens and try again.") from exc


def _render_page(page, target):
    width, height = page.get_size()
    if not all(math.isfinite(side) and side > 0 for side in (width, height)):
        raise SourceError("A slide page has an invalid size.")
    bitmap = page.render(scale=MAX_PAGE_SIDE / max(width, height), may_draw_forms=False)
    try:
        with bitmap.to_pil() as image:
            image.save(target, format="PNG")
    finally:
        bitmap.close()
    text_page = page.get_textpage()
    try:
        if text_page.count_chars() > MAX_PAGE_TEXT:
            content = text_page.get_text_range(0, MAX_PAGE_TEXT)
        else:
            content = text_page.get_text_bounded()
        return NON_TEXT.sub("", content).strip()
    finally:
        text_page.close()


def _normalize(text):
    text = unicodedata.normalize("NFKD", text.casefold().replace("đ", "d"))
    return "".join(char for char in text if not unicodedata.combining(char))


ALIGNMENT_STOP = {_normalize(word) for word in STOP_WORDS} | {
    "the", "and", "for", "are", "was", "not", "has", "its", "but",
    "slide", "page", "trang", "trinh", "bay", "tiep", "theo",
}


def _terms(text):
    return set(WORDS.findall(_normalize(text))) - ALIGNMENT_STOP


def _title_terms(pages):
    occurrences = Counter(term for content in pages for term in _terms(content))
    titles = []
    for content in pages:
        title = set()
        for line in content.splitlines():
            terms = _terms(line)
            if 0 < len(terms) <= 6 and any(occurrences[word] == 1 for word in terms):
                title = terms
                break
        titles.append(title)
    return titles


def _title_start(title, segments, matched_segment, minimum):
    """Use the first nearby sentence naming a slide's distinct short heading."""
    if title:
        for segment in segments[max(0, matched_segment - 2):matched_segment + 1]:
            for sentence in SENTENCE.finditer(segment["text"]):
                if title <= _terms(sentence[1]):
                    offset = sentence.start(1) / len(segment["text"])
                    start = segment["start"] + (segment.get("end", segment["start"]) - segment["start"]) * offset
                    if start > minimum:
                        return start
    return segments[matched_segment]["start"]


def align_slides(pages, segments, duration):
    """Find the best ordered text matches, then interpolate unmatched slides."""
    timed = [segment for segment in segments if "start" in segment]
    timed.sort(key=lambda segment: segment["start"])
    transcript_terms = [_terms(segment["text"]) for segment in timed]
    frequencies = Counter(term for terms in transcript_terms for term in terms)
    weights = {term: math.log1p(len(timed) / count) for term, count in frequencies.items()}

    # Each cell chooses between skipping a page, skipping a segment, or matching both.
    scores = [0.0] * (len(timed) + 1)
    decisions = []
    for content in pages:
        terms = _terms(content)
        current = [0.0]
        moves = bytearray(len(scores))
        for index, speech in enumerate(transcript_terms, 1):
            best, move = scores[index], 0
            if current[-1] > best:
                best, move = current[-1], 1
            overlap = terms & speech
            fraction = len(overlap) / min(len(terms), len(speech)) if overlap else 0.0
            informative = len(overlap) >= 2 and fraction >= 0.25
            if len(terms) == len(overlap) == 1:
                informative = frequencies[next(iter(overlap))] <= max(1, len(timed) // 5)
            if informative:
                candidate = scores[index - 1] + sum(weights[word] for word in overlap) * fraction
                if candidate > best:
                    best, move = candidate, 2
            current.append(best)
            moves[index] = move
        decisions.append(moves)
        scores = current

    matches = {}
    page, segment = len(pages), len(timed)
    while page > 0 and segment > 0:
        move = decisions[page - 1][segment]
        if move == 2:
            matches[page - 1] = segment - 1
        if move != 0:
            segment -= 1
        if move != 1:
            page -= 1

    anchors = {len(pages): duration}
    previous = 0
    titles = _title_terms(pages)
    for page, segment in sorted(matches.items()):
        if page == 0:
            anchors[page] = 0
            continue
        start = min(timed[segment]["start"], _title_start(titles[page], timed, segment, previous))
        if start > previous:
            anchors[page] = start
            previous = start

    timeline = []
    boundaries = sorted(anchors)
    left_page, left_time = 0, 0
    right_index = 0
    for index, content in enumerate(pages):
        right_page = boundaries[right_index]
        right_time = anchors[right_page]
        if index == right_page:
            start, method = right_time, "matched"
            left_page, left_time = index, start
            right_index += 1
        else:
            start = left_time + (right_time - left_time) * (index - left_page) / (right_page - left_page)
            method = "estimated"
        timeline.append({"page": index + 1, "start": round(start, 3), "text": content, "method": method})
    return timeline
