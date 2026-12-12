import hashlib
import re
import urllib.request
from functools import cache
from pathlib import Path

MIN_WORDS = 20
RATING_STARS = "★☆⭐"
STARS = RATING_STARS + "✦✩✪✫✬✭✮✯✰*"
PIPE_FOR_I = re.compile(r"^\|[ ']|\s\|(?:'| [a-z])", re.MULTILINE)
STAR_ROW = re.compile(rf"^(?:[{STARS}\s]+|[{STARS}]{{3,}}.*|.*[{RATING_STARS}]{{3,}}.*)$")
LONE_NUMBER = re.compile(r"\d{1,2}")
LID_URL = "https://dl.fbaipublicfiles.com/fasttext/supervised-models/lid.176.bin"
LID_SHA256 = "7e69ec5451bc261cc7844e49e4792a85d7f09c06789ec800fc4a44aec362764e"
LID_PATH = Path.home() / ".cache" / "copium" / "lid.176.bin"
MIN_ENGLISH = 0.18
ANY_LANGUAGE_TYPES = ("testimonials",)


def lines(text):
    return [line.strip() for line in text.splitlines() if line.strip()]


def has_star_row(text):
    return any(STAR_ROW.match(line) for line in lines(text))


def flagged_swipe(record, block):
    return bool(record["flags"])


def no_fit(record, block):
    return block["noFitReason"] is not None


def under_20_words(record, block):
    return len(block["text"].split()) < MIN_WORDS


def pipe_for_i(record, block):
    return PIPE_FOR_I.search(block["text"]) is not None


def type_mismatch(record, block):
    return block["type"] != "testimonials" and has_star_row(block["text"])


def star_rows(record, block):
    return has_star_row(block["text"])


def ui_lines(record, block):
    rows = lines(block["text"])
    widgets = [row for row in rows if not any(c.isalnum() for c in row) or LONE_NUMBER.fullmatch(row)]
    return len(rows) >= 5 and len(widgets) / len(rows) > 0.2


def dup_lines(record, block):
    rows = lines(block["text"])
    return bool(rows) and (len(rows) - len(set(rows))) / len(rows) > 0.3


QUALITY_FILTERS = [pipe_for_i, type_mismatch, star_rows, ui_lines, dup_lines]
FILTERS = [flagged_swipe, no_fit, under_20_words, *QUALITY_FILTERS]
QUALITY_REASONS = tuple(f.__name__ for f in QUALITY_FILTERS)
REASONS = tuple(f.__name__ for f in FILTERS)


def drop_reason(record, block):
    return next((f.__name__ for f in FILTERS if f(record, block)), None)


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


@cache
def language_model():
    import fasttext

    if not LID_PATH.exists():
        LID_PATH.parent.mkdir(parents=True, exist_ok=True)
        partial = LID_PATH.with_suffix(".part")
        urllib.request.urlretrieve(LID_URL, partial)
        partial.rename(LID_PATH)
    if sha256(LID_PATH) != LID_SHA256:
        raise SystemExit(f"{LID_PATH} does not match sha256 {LID_SHA256}: delete it and build again")
    return fasttext.load_model(str(LID_PATH))


def english_probability(text):
    labels, scores = language_model().predict(text.replace("\n", " "), k=176)
    return dict(zip(labels, scores)).get("__label__en", 0.0)


def not_english(record, block):
    return block["type"] not in ANY_LANGUAGE_TYPES and english_probability(block["text"]) < MIN_ENGLISH


def normalized(text):
    return " ".join(text.split()).casefold()


def repeats(sections):
    seen = set()
    for record, block in sections:
        key = (record["versionId"], normalized(block["text"]))
        if key in seen:
            yield record, block
        seen.add(key)


def dirty_sections(sections):
    sections = list(sections)
    found = [(r, b, "not_english") for r, b in sections if not_english(r, b)] + [(r, b, "repeat") for r, b in repeats(sections)]
    return sorted(found, key=lambda f: (f[0]["swipeId"], f[0]["versionId"], f[1]["id"], f[2]))
