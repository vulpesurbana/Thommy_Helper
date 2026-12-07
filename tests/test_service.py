import re

import pytest
from PIL import Image, ImageDraw, ImageFont

from thommy import ocr
from thommy.checkers import LanguageToolChecker, Match
from thommy.service import check_image

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def image_with_text(lines, dark=False, size=16):
    bg, fg = ((30, 30, 36), (220, 220, 220)) if dark else ((255, 255, 255), (20, 20, 20))
    image = Image.new("RGB", (640, 40 + 30 * len(lines)), bg)
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(FONT, size)
    for i, line in enumerate(lines):
        draw.text((20, 20 + 30 * i), line, fill=fg, font=font)
    return image


class WordChecker:
    """Test checker: reports every occurrence of certain words as a typo."""

    def __init__(self, *words):
        self.words = words

    def check(self, text):
        return [
            Match(m.start(), len(w), f"Typo: {w}", "spelling", ["?"])
            for w in self.words
            for m in re.finditer(re.escape(w), text)
        ]


@pytest.mark.parametrize("dark", [False, True])
def test_ocr_recognizes_text_with_positions(dark):
    image = image_with_text(["This is a small test.", "Second line here."], dark=dark)
    lines = ocr.recognize(image)
    assert [l.text for l in lines] == ["This is a small test.", "Second line here."]
    assert lines[0].box.y < lines[1].box.y
    assert 15 <= lines[0].words[0].box.x <= 25


def test_issue_lands_at_the_right_position():
    image = image_with_text(["Today is a beautiful day.", "The otter swims in the rivr."])
    issues = check_image(image, WordChecker("rivr"), offset=(100, 200))
    assert len(issues) == 1
    issue = issues[0]
    assert issue.text == "rivr" and issue.animal == "otter"
    # second line, right of "swims", in screen coordinates
    assert 200 + 45 <= issue.box.y <= 200 + 60
    assert issue.box.x > 100 + 150


def test_languagetool_response_is_converted():
    m = {"offset": 4, "length": 4, "message": "Possible spelling mistake",
         "replacements": [{"value": "river"}, {"value": "a"}, {"value": "b"}, {"value": "c"}],
         "rule": {"category": {"id": "TYPOS"}}}
    match = LanguageToolChecker._convert(m)
    assert (match.start, match.length, match.kind) == (4, 4, "spelling")
    assert match.suggestions == ["river", "a", "b"]
