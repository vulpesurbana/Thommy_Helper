"""Tiny language detection: German or English.

Good enough to route screen text to the right checker. Counts frequent
function words of each language; lines without a clear signal take the
language of their neighbours.
"""

from __future__ import annotations

import re

_WORDS = {
    "de": set("""der die das den dem des ein eine einen einem einer und oder aber nicht
        ist sind war waren wird werden hat haben ich du er sie es wir ihr mit von zu
        im in auf für bei nach aus auch noch nur schon wie wenn dass weil sich mein dein
        heute ja nein kein keine diese dieser dieses über unter am vom zum zur""".split()),
    "en": set("""the a an and or but not is are was were will be been has have had i you
        he she it we they with of to in on for at by from also only just how if that
        because this these those there their my your what which who would could should
        do does did can about into than then""".split()),
}
_TOKEN = re.compile(r"[A-Za-zÄÖÜäöüß]+")


def score(line: str) -> dict[str, int]:
    tokens = [t.lower() for t in _TOKEN.findall(line)]
    result = {lang: sum(t in words for t in tokens) for lang, words in _WORDS.items()}
    if any(ch in line for ch in "äöüÄÖÜß"):
        result["de"] += 2
    return result


def detect(text: str) -> str | None:
    s = score(text)
    if s["de"] == s["en"]:
        return None
    return "de" if s["de"] > s["en"] else "en"


def detect_lines(text: str, default: str = "de") -> list[tuple[str, int, str]]:
    """Split ``text`` into runs of lines with the same language.

    Returns (language, start offset, chunk) per run; offsets refer to ``text``.
    """
    lines = text.split("\n")
    langs = [detect(line) for line in lines]
    # lines without a clear signal take the language of the nearest decided line
    decided = [i for i, l in enumerate(langs) if l]
    for i, l in enumerate(langs):
        if l is None:
            langs[i] = langs[min(decided, key=lambda j: abs(j - i))] if decided else default

    runs, pos = [], 0
    for line, lang in zip(lines, langs):
        if runs and runs[-1][0] == lang:
            runs[-1][2].append(line)
        else:
            runs.append((lang, pos, [line]))
        pos += len(line) + 1
    return [(lang, start, "\n".join(chunk)) for lang, start, chunk in runs]
