"""Screen text recognition with Tesseract.

Returns the recognized text line by line, with every word keeping its
position on screen. This way, errors found in the text can be mapped
back to a location on screen.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pytesseract
from PIL import Image, ImageChops, ImageFilter, ImageOps, ImageStat


@dataclass(frozen=True)
class Box:
    x: int
    y: int
    w: int
    h: int

    @staticmethod
    def merge(boxes: list["Box"]) -> "Box":
        x1 = min(b.x for b in boxes)
        y1 = min(b.y for b in boxes)
        x2 = max(b.x + b.w for b in boxes)
        y2 = max(b.y + b.h for b in boxes)
        return Box(x1, y1, x2 - x1, y2 - y1)


@dataclass
class Word:
    text: str
    box: Box
    confidence: float
    start: int = 0  # character position within the line text
    end: int = 0


@dataclass
class Line:
    words: list[Word] = field(default_factory=list)

    @property
    def text(self) -> str:
        return " ".join(w.text for w in self.words)

    @property
    def box(self) -> Box:
        return Box.merge([w.box for w in self.words])

    def words_in_range(self, start: int, end: int) -> list[Word]:
        """All words that overlap the character range [start, end)."""
        return [w for w in self.words if w.start < max(end, start + 1) and w.end > start]


def _binarize(gray: Image.Image, radius: int = 20, margin: int = 35) -> Image.Image:
    """Turn the image into pure black text on white with a local threshold.

    Every pixel is compared with the average of its surroundings: a pixel
    clearly darker than its neighbourhood becomes black, everything else
    white. This handles dim text (line numbers, comments) and text on colored
    bars (status lines, tabs) alike, where one global threshold fails.
    """
    local_mean = gray.filter(ImageFilter.BoxBlur(radius))
    darker = ImageChops.subtract(local_mean, gray)  # > 0 where pixel is darker than its surroundings
    return darker.point(lambda v: 0 if v > margin else 255)


def _prepare(image: Image.Image, scale: float) -> Image.Image:
    """Grayscale, invert dark themes, boost contrast, scale up and binarize.

    Screen text is often small and sometimes dim; Tesseract recognizes it much
    better when it is scaled up and solid black on white.
    """
    gray = ImageOps.grayscale(image)
    if ImageStat.Stat(gray).mean[0] < 110:  # dark background, e.g. a terminal
        gray = ImageOps.invert(gray)
    gray = ImageOps.autocontrast(gray, cutoff=1)
    if scale != 1:
        gray = gray.resize(
            (round(gray.width * scale), round(gray.height * scale)),
            Image.LANCZOS,
        )
    return _binarize(gray)


def recognize(
    image: Image.Image,
    languages: str = "deu+eng",
    scale: float = 2.0,
    min_confidence: float = 30.0,
    offset: tuple[int, int] = (0, 0),
    psm: int = 3,
    extra_config: str = "",
) -> list[Line]:
    """Recognize text in the image and return lines with word positions.

    ``offset`` is the position of the captured area on screen, so that the
    boxes come back in screen coordinates. ``psm`` is Tesseract's page
    segmentation mode (3 = automatic, 6 = one uniform block of text).
    """
    prepared = _prepare(image, scale)
    data = pytesseract.image_to_data(
        prepared,
        lang=languages,
        config=f"--psm {psm} {extra_config}".strip(),
        output_type=pytesseract.Output.DICT,
    )

    lines: dict[tuple[int, int, int], Line] = {}
    for i, text in enumerate(data["text"]):
        text = text.strip()
        conf = float(data["conf"][i])
        if not text or conf < min_confidence:
            continue
        box = Box(
            round(data["left"][i] / scale) + offset[0],
            round(data["top"][i] / scale) + offset[1],
            round(data["width"][i] / scale),
            round(data["height"][i] / scale),
        )
        key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
        lines.setdefault(key, Line()).words.append(Word(text, box, conf))

    result = []
    for line in lines.values():
        pos = 0
        for word in line.words:
            word.start = pos
            word.end = pos + len(word.text)
            pos = word.end + 1
        result.append(line)
    result.sort(key=lambda l: (l.box.y, l.box.x))
    return result


def recognize_region(image: Image.Image, box: Box, offset: tuple[int, int] = (0, 0),
                     **kwargs) -> list[Line]:
    """Recognize text in one region of the image only.

    The region gets its own contrast threshold, which helps with text on
    colored bars (status lines, tabs, buttons).
    """
    crop = image.crop((box.x, box.y, box.x + box.w, box.y + box.h))
    kwargs.setdefault("psm", 6)
    return recognize(crop, offset=(offset[0] + box.x, offset[1] + box.y), **kwargs)
