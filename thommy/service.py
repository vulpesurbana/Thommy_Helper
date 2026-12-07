"""The checker service: image in, issues with screen position and animal out.

Try it:

    python -m thommy.service screenshot.png
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass

from PIL import Image

from . import ocr
from .checkers import Checker, LanguageToolChecker

# Provisional mapping error kind → animal (not final yet)
ANIMALS = {
    "spelling": "otter",
    "grammar": "sea_lion",
    "style": "sea_lion",
    "code": "raccoon",
}


@dataclass
class Issue:
    box: ocr.Box
    text: str
    message: str
    kind: str
    animal: str
    suggestions: list[str]


def check_lines(lines: list[ocr.Line], checker: Checker) -> list[Issue]:
    """Check the lines as one text and map matches back to the word boxes."""
    texts, starts = [], []
    pos = 0
    for line in lines:
        starts.append(pos)
        texts.append(line.text)
        pos += len(line.text) + 1  # line break
    text = "\n".join(texts)

    issues = []
    for m in checker.check(text):
        # find the line in which the match starts
        idx = max(i for i, s in enumerate(starts) if s <= m.start)
        line = lines[idx]
        local = m.start - starts[idx]
        words = line.words_in_range(local, local + m.length)
        if not words:
            continue
        issues.append(Issue(
            box=ocr.Box.merge([w.box for w in words]),
            text=text[m.start:m.start + m.length],
            message=m.message,
            kind=m.kind,
            animal=ANIMALS.get(m.kind, "otter"),
            suggestions=m.suggestions,
        ))
    return issues


def check_image(image: Image.Image, checker: Checker | None = None,
                offset: tuple[int, int] = (0, 0)) -> list[Issue]:
    lines = ocr.recognize(image, offset=offset)
    return check_lines(lines, checker or LanguageToolChecker())


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Check an image via OCR and print issues as JSON")
    p.add_argument("image")
    p.add_argument("--languagetool", default="http://localhost:8081",
                   help="address of the LanguageTool server")
    p.add_argument("--ocr-only", action="store_true", help="only print the recognized text")
    args = p.parse_args(argv)

    image = Image.open(args.image)
    if args.ocr_only:
        for line in ocr.recognize(image):
            print(line.box, line.text)
        return 0
    issues = check_image(image, LanguageToolChecker(args.languagetool))
    json.dump([asdict(i) for i in issues], sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
