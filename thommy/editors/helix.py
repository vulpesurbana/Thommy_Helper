"""Helix editor profile.

Works with Helix's default look:

- absolute line numbers in the gutter, followed by a spacer and the diff gutter
- a status line starting with the mode (``NOR``, ``INS``, ``SEL``) followed by
  the file name

Detection:

1. Line numbers are read from the gutter and fitted to a straight line
   (y = a + n × row height), so a few misread numbers or empty lines don't matter.
2. The status line is searched below the code. Because it sits on a colored bar,
   that strip is read a second time with its own contrast threshold.
3. Because the terminal uses a fixed-width font, a diagnostic's column becomes
   an x position: text origin + column × character width.
"""

from __future__ import annotations

import re
import statistics
from itertools import combinations

from PIL import Image

from .. import ocr
from ..diagnostics import Diagnostic
from ..ocr import Box, Line, Word
from . import EditorView

_NUMBER = re.compile(r"^\d{1,6}$")


def _close(a: str, b: str) -> bool:
    """Equal, or one OCR slip apart (e.g. "MOR" for "NOR")."""
    return len(a) == len(b) and sum(x != y for x, y in zip(a, b)) <= 1


class HelixProfile:
    name = "helix"

    def __init__(self, options: dict):
        self.mode_names = [m.upper() for m in options.get("mode_names", ["NOR", "INS", "SEL"])]
        self.line_numbers = options.get("line_numbers", "absolute")
        self.gutter_after_numbers = options.get("gutter_after_numbers", 2)
        self.skip_text_check = options.get("skip_text_check", True)

    # --- status line -----------------------------------------------------

    def _is_mode(self, text: str) -> bool:
        text = text.strip(".,:;|[]()").upper()
        return any(_close(text, m) for m in self.mode_names)

    def _find_status(self, words: list[Word], below: float) -> tuple[float, str] | None:
        """A mode name with a file name right next to it, below ``below``."""
        modes = [w for w in words if w.box.y > below and self._is_mode(w.text)]
        for mode in sorted(modes, key=lambda w: w.box.y):
            right = [w for w in words
                     if w.box.x > mode.box.x + mode.box.w
                     and abs(w.box.y - mode.box.y) < max(mode.box.h, w.box.h)
                     and not self._is_mode(w.text)]
            if right:
                file = min(right, key=lambda w: w.box.x)
                return min(mode.box.y, file.box.y), file.text
        return None

    # --- gutter ----------------------------------------------------------

    @staticmethod
    def _fit(anchors: list[tuple[int, float, Box]]):
        """Robust fit y = a + b*n (median of pairwise slopes), outliers dropped."""
        slopes = [(y2 - y1) / (n2 - n1)
                  for (n1, y1, _), (n2, y2, _) in combinations(anchors, 2) if n2 != n1]
        if not slopes:
            return None
        b = statistics.median(slopes)
        if b <= 0:
            return None
        a = statistics.median(y - b * n for n, y, _ in anchors)
        good = [(n, y, box) for n, y, box in anchors if abs(a + b * n - y) < b / 2]
        return (a, b, good) if len(good) >= 2 else None

    def detect(self, lines: list[Line], image: Image.Image | None = None,
               offset: tuple[int, int] = (0, 0)) -> EditorView | None:
        if self.line_numbers != "absolute":
            return None  # relative line numbers are not supported yet

        anchors = []  # (line number, row y, number box)
        for row in lines:
            first = row.words[0]
            if _NUMBER.match(first.text) and len(row.words) >= 2:
                anchors.append((int(first.text), row.box.y, first.box))
        if len(anchors) < 2:
            return None
        fit = self._fit(anchors)
        if not fit:
            return None
        a, b, good = fit
        last_anchor_y = max(y for _, y, _ in good)

        # status line: first from the normal OCR result, then from a second pass
        words = [w for line in lines for w in line.words]
        status = self._find_status(words, below=last_anchor_y + b / 2)
        if status is None and image is not None:
            top = max(0, round(last_anchor_y + b / 2) - offset[1])
            height = min(image.height - top, round(b * 4))
            if height > 0:
                strip = Box(0, top, image.width, height)
                extra = [w for l in ocr.recognize_region(image, strip, offset) for w in l.words]
                status = self._find_status(extra, below=last_anchor_y + b / 2)
        if status is None:
            return None  # gutter alone is not enough to be sure it's Helix
        status_y, file = status

        rows = [l for l in lines if l.box.y + l.box.h / 2 < status_y]
        steps: list[float] = []   # start-to-start distance of neighbouring words
        widths: list[float] = []  # fallback: ink width per character
        for row in rows:
            code = row.words[1:] if _NUMBER.match(row.words[0].text) else row.words
            # words in code are usually separated by exactly one space
            steps += [(q.box.x - p.box.x) / (len(p.text) + 1) for p, q in zip(code, code[1:])]
            widths += [w.box.w / len(w.text) for w in row.words if len(w.text) >= 3]
        if not widths:
            return None
        char_width = statistics.median(steps) if len(steps) >= 3 else statistics.median(widths)

        # line numbers are right-aligned, so their right edges line up
        number_right = statistics.median(box.x + box.w for _, _, box in good)
        origin = number_right + char_width * self.gutter_after_numbers

        first_line = round((min(r.box.y for r in rows) - a) / b)
        last_line = round((max(r.box.y for r in rows) - a) / b)
        text_height = round(statistics.median(r.box.h for r in rows))
        return EditorView("helix", file, first_line, last_line, a, b, text_height,
                          origin, char_width, self.skip_text_check)

    def locate(self, view: EditorView, diagnostic: Diagnostic) -> Box | None:
        line_no = diagnostic.line + 1  # LSP lines are 0-based
        if not view.first_line <= line_no <= view.last_line:
            return None  # scrolled out of view
        same_line = diagnostic.end_line == diagnostic.line
        end_col = diagnostic.end_col if same_line else diagnostic.start_col + 1
        width = max(1, end_col - diagnostic.start_col)
        x = view.text_origin_x + diagnostic.start_col * view.char_width
        return Box(round(x), round(view.row_y(line_no)),
                   round(width * view.char_width), view.text_height)
