"""Helix editor profile.

Works with Helix's default look and the common variations:

- line numbers in the gutter, **absolute** (default) or **relative**
  (``editor.line-number = "relative"``), detected automatically
- **soft wrap**: wrapped rows have no line number and start after the wrap
  indicator (default ``↪ ``)
- a status line with the mode (``NOR``, ``INS``, ``SEL``), the file name and
  the cursor position (``12:5``)

Detection builds a model of the text area, one entry per screen row:

1. Read the line numbers in the gutter. Rows are evenly spaced, so each OCR
   line gets a row index (slot), even if numbers are misread or rows are empty.
2. Decide absolute vs. relative: absolute numbers increase down the screen;
   relative numbers form a "V" around the cursor row.
3. Assign each slot its line number. A slot without a number is a soft-wrap
   continuation if the numbers around it leave no room for another line.
4. Because the terminal uses a fixed-width font, a visible column becomes an
   x position: row start + column × character width.

Tabs and wide characters are handled by the LSP proxy, which converts
diagnostic columns into visible columns (see ``thommy.textcols``).
"""

from __future__ import annotations

import re
import statistics

from PIL import Image

from .. import ocr
from ..diagnostics import Diagnostic
from ..ocr import Box, Line, Word
from . import EditorView, Row

_NUMBER = re.compile(r"^\d{1,6}$")
_POSITION = re.compile(r"^(\d+):(\d+)$")


def _close(a: str, b: str) -> bool:
    """Equal, or one OCR slip apart (e.g. "MOR" for "NOR")."""
    return len(a) == len(b) and sum(x != y for x, y in zip(a, b)) <= 1


class HelixProfile:
    name = "helix"

    def __init__(self, options: dict):
        self.mode_names = [m.upper() for m in options.get("mode_names", ["NOR", "INS", "SEL"])]
        self.line_numbers = options.get("line_numbers", "auto")
        self.gutter_after_numbers = options.get("gutter_after_numbers", 2)
        self.skip_text_check = options.get("skip_text_check", True)
        self.wrap_indicator_width = options.get("wrap_indicator_width", 2)

    # --- status line -----------------------------------------------------

    def _is_mode(self, text: str) -> bool:
        text = text.strip(".,:;|[]()").upper()
        return any(_close(text, m) for m in self.mode_names)

    def _find_status(self, words: list[Word], below: float):
        """A mode name with the file name right next to it, below ``below``.

        Returns (y, file name, cursor line or None).
        """
        modes = [w for w in words if w.box.y > below and self._is_mode(w.text)]
        for mode in sorted(modes, key=lambda w: w.box.y):
            same_row = [w for w in words
                        if abs(w.box.y - mode.box.y) < max(mode.box.h, w.box.h)]
            right = [w for w in same_row
                     if w.box.x > mode.box.x + mode.box.w and not self._is_mode(w.text)
                     and not _POSITION.match(w.text)]
            if right:
                file = min(right, key=lambda w: w.box.x)
                cursor = next((int(m.group(1)) for w in same_row
                               if (m := _POSITION.match(w.text.strip(".,")))), None)
                return min(mode.box.y, file.box.y), file.text, cursor
        return None

    # --- helpers ---------------------------------------------------------

    @staticmethod
    def _merge_rows(lines: list[Line]) -> list[Line]:
        """Join OCR lines that sit on the same screen row.

        Tesseract may split a row into several lines when there is a wide gap,
        e.g. between a line number and indented code.
        """
        merged: list[Line] = []
        for line in sorted(lines, key=lambda l: l.box.y + l.box.h / 2):
            center = line.box.y + line.box.h / 2
            if merged:
                last = merged[-1]
                last_center = last.box.y + last.box.h / 2
                if abs(center - last_center) < min(line.box.h, last.box.h) / 2:
                    merged[-1] = Line(sorted(last.words + line.words, key=lambda w: w.box.x))
                    continue
            merged.append(Line(list(line.words)))
        return merged

    @staticmethod
    def _word_points(lines: list[Line]) -> list[list[tuple[int, int]]]:
        """Per row: (characters before the word, x of the word) for every code word."""
        rows = []
        for row in lines:
            code = row.words[1:] if _NUMBER.match(row.words[0].text) else row.words
            points, chars = [], 0
            for i, word in enumerate(code):
                if i:
                    chars += len(code[i - 1].text) + 1
                points.append((chars, word.box.x))
            if len(points) >= 2:
                rows.append(points)
        return rows

    def _char_width(self, lines: list[Line], rough: float | None = None) -> float | None:
        """Width of one terminal cell.

        In each row, a word's x position grows by one cell per character before
        it (words in code are usually separated by one space): x = offset + n × cw.

        Without ``rough``, a robust first estimate is returned: the median over
        neighbouring words. With ``rough``, words that don't fit it (e.g. aligned
        with several spaces) are dropped and a regression over all rows, with its
        own offset per row, averages out the slightly different ink edges of the glyphs.
        """
        rows = self._word_points(lines)
        if rough is None:
            ratios = [(x2 - x1) / (n2 - n1) for points in rows
                      for (n1, x1), (n2, x2) in zip(points, points[1:])]
            if len(ratios) >= 3:
                return statistics.median(ratios)
            widths = [w.box.w / len(w.text) for row in lines for w in row.words if len(w.text) >= 3]
            return statistics.median(widths) if widths else None

        num = den = 0.0
        for points in rows:
            offset = statistics.median(x - n * rough for n, x in points)
            good = [(n, x) for n, x in points if abs(offset + n * rough - x) < 0.4 * rough]
            if len(good) < 2:
                continue
            n_mean = sum(n for n, _ in good) / len(good)
            x_mean = sum(x for _, x in good) / len(good)
            num += sum((n - n_mean) * (x - x_mean) for n, x in good)
            den += sum((n - n_mean) ** 2 for n, _ in good)
        refined = num / den if den else None
        # accept the refinement only if it stays close to the rough estimate
        return refined if refined and abs(refined - rough) < 0.15 * rough else rough

    @staticmethod
    def _row_height(numbered_ys: list[float], all_ys: list[float]) -> float | None:
        """Distance between two screen rows.

        Neighbouring text rows (numbered or not) are one row apart, so their
        typical distance is the base. Gaps between numbered rows are whole
        multiples of it (empty lines, wrapped rows, misreads); dividing them
        out gives a precise estimate.
        """
        def gaps(ys):
            ys = sorted(set(ys))
            return [b - a for a, b in zip(ys, ys[1:]) if b - a > 2]
        all_gaps, numbered_gaps = gaps(all_ys), gaps(numbered_ys)
        if not numbered_gaps:
            return None
        base = statistics.median(all_gaps or numbered_gaps)
        singles = [d / max(1, round(d / base)) for d in numbered_gaps]
        return statistics.median(singles)

    def _gutter_pass(self, image: Image.Image, lines: list[Line], offset: tuple[int, int],
                     cw: float) -> list[Line]:
        """Read the gutter again, digits only, and add numbers the first pass missed.

        Tesseract often drops short, isolated text such as single-digit line
        numbers. The gutter is the strip left of where the text starts, above
        the status line.
        """
        mode_ys = [w.box.y for l in lines for w in l.words if self._is_mode(w.text)]
        status_y = min(mode_ys) if mode_ys else None
        text = [l for l in lines if status_y is None or l.box.y + l.box.h / 2 < status_y]
        if not text:
            return lines
        starts = [l.words[0].box.x for l in text if not _NUMBER.match(l.words[0].text)]
        starts += [l.words[1].box.x for l in text
                   if _NUMBER.match(l.words[0].text) and len(l.words) > 1]
        if not starts:
            return lines
        # the text starts where at least two rows start (a single misread word
        # near the gutter must not count); numbers end ``gutter_after_numbers``
        # cells before that
        starts.sort()
        shared = [x for i, x in enumerate(starts)
                  if any(abs(x - y) < cw / 2 for j, y in enumerate(starts) if j != i)]
        text_start = shared[0] if shared else starts[0]
        right = round(text_start - cw * (self.gutter_after_numbers - 0.5)) - offset[0]
        top = max(0, min(l.box.y for l in text) - offset[1] - 4)
        bottom = (status_y if status_y is not None
                  else max(l.box.y + l.box.h for l in text)) - offset[1]
        if right < cw or bottom <= top:
            return lines
        gutter = ocr.recognize_region(image, Box(0, top, right, bottom - top), offset,
                                      extra_config="-c tessedit_char_whitelist=0123456789")
        # inside the gutter only digits make sense: anything else the first pass
        # read there is a misread line number
        result = []
        for l in lines:
            above_status = status_y is None or l.box.y + l.box.h / 2 < status_y
            words = [w for w in l.words
                     if not above_status or _NUMBER.match(w.text)
                     or w.box.x + w.box.w > right + offset[0] + cw / 2]
            if words:
                result.append(Line(words))
        for g in gutter:
            for word in g.words:
                if not _NUMBER.match(word.text):
                    continue
                center = word.box.y + word.box.h / 2
                row = next((l for l in result
                            if abs(l.box.y + l.box.h / 2 - center) < max(l.box.h, word.box.h) / 2), None)
                if row is None:
                    result.append(Line([word]))
                elif not _NUMBER.match(row.words[0].text):
                    row.words.insert(0, word)
        return sorted(result, key=lambda l: l.box.y)

    def _relative_cursor(self, numbers: dict[int, int], slots: range,
                         cursor_line: int | None) -> int:
        """Slot of the cursor row: the center of the "V" of relative numbers.

        The cursor row shows its absolute line number; if that matches the
        cursor position in the status line, it decides. Otherwise (e.g. the
        number was not read) every slot is a candidate and the best "V" wins.
        """
        if cursor_line:
            showing = [k for k, n in numbers.items() if n == cursor_line]
            if len(showing) == 1 and cursor_line > 1:
                return showing[0]

        def score(c: int) -> float:
            s = 0.0
            for k, n in numbers.items():
                if k == c:
                    continue
                d = abs(k - c)
                s += 1 if n == d else (0.5 if 0 < n < d else 0)  # wrapped rows shrink distances
            return s
        return max(slots, key=lambda c: (score(c), numbers.get(c, 0)))

    # --- detection -------------------------------------------------------

    def detect(self, lines: list[Line], image: Image.Image | None = None,
               offset: tuple[int, int] = (0, 0)) -> EditorView | None:
        if self.line_numbers not in ("auto", "absolute", "relative"):
            return None
        lines = self._merge_rows(lines)
        cw = self._char_width(lines)  # rough; refined once the status line is known
        if not cw:
            return None

        # 1. line numbers in the gutter (right-aligned, so right edges line up)
        if image is not None:
            lines = self._gutter_pass(image, lines, offset, cw)
        candidates = [(l, l.words[0]) for l in lines if _NUMBER.match(l.words[0].text)]
        with_code = [w.box.x + w.box.w for l, w in candidates if len(l.words) >= 2]
        if len(with_code) < 2:
            return None
        number_right = statistics.median(with_code)
        numbered = [(l, w) for l, w in candidates
                    if abs(w.box.x + w.box.w - number_right) < cw]
        b = self._row_height([l.box.y for l, _ in numbered], [l.box.y for l in lines])
        if not b:
            return None
        last_number_y = max(l.box.y for l, _ in numbered)

        # status line: from the normal OCR result, else from a second pass
        words = [w for line in lines for w in line.words]
        status = self._find_status(words, below=last_number_y + b / 2)
        if status is None and image is not None:
            top = max(0, round(last_number_y + b / 2) - offset[1])
            height = min(image.height - top, round(b * 4))
            if height > 0:
                strip = Box(0, top, image.width, height)
                extra = [w for l in ocr.recognize_region(image, strip, offset) for w in l.words]
                status = self._find_status(extra, below=last_number_y + b / 2)
        if status is None:
            return None  # gutter alone is not enough to be sure it's Helix
        status_y, file, cursor_line = status

        # slots: evenly spaced rows above the status line
        text_rows = [l for l in lines if l.box.y + l.box.h / 2 < status_y]
        cw = self._char_width(text_rows, rough=cw)
        y_ref = numbered[0][0].box.y
        slot = lambda y: round((y - y_ref) / b)
        y_ref = statistics.median(l.box.y - slot(l.box.y) * b for l, _ in numbered)
        displayed = {slot(l.box.y): int(w.text) for l, w in numbered}
        content = {slot(l.box.y): l for l in text_rows}
        origin = number_right + cw * self.gutter_after_numbers

        # 2. absolute or relative? Try the likelier one first, keep the first
        #    that gives a consistent picture.
        order = sorted(displayed)
        rising = sum(displayed[k2] > displayed[k1] for k1, k2 in zip(order, order[1:]))
        if self.line_numbers == "auto":
            modes = ["absolute", "relative"] if rising >= 0.8 * (len(order) - 1) \
                else ["relative", "absolute"]
        else:
            modes = [self.line_numbers]

        last_slot = slot(status_y) - 1
        first_slot = min(min(content, default=order[0]), order[0])
        for mode in modes:
            absolute = self._numbering(mode, displayed, range(first_slot, last_slot + 1),
                                       cursor_line)
            if absolute is None:
                continue
            rows = self._build_rows(absolute, content, y_ref, b, origin, cw, last_slot)
            if rows and self._consistent(rows, cursor_line):
                break
        else:
            return None
        text_height = round(statistics.median(l.box.h for l in text_rows)) if text_rows else round(b)
        return EditorView("helix", file, rows, text_height, cw, self.skip_text_check, mode)

    def _numbering(self, mode: str, displayed: dict[int, int], slots: range,
                   cursor_line: int | None) -> dict[int, int] | None:
        """Absolute line number per numbered slot."""
        if mode == "absolute":
            return dict(displayed)
        c = self._relative_cursor(displayed, slots, cursor_line)
        cursor = cursor_line or displayed.get(c)
        if not cursor:
            return None
        absolute = {k: cursor - n if k < c else cursor + n for k, n in displayed.items() if k != c}
        absolute[c] = cursor
        return absolute

    @staticmethod
    def _consistent(rows: list[Row], cursor_line: int | None) -> bool:
        """Line numbers start at 1, never go backwards, and Helix always keeps the
        cursor line visible."""
        lines = [r.line for r in rows]
        if min(lines) < 1 or any(b < a for a, b in zip(lines, lines[1:])):
            return False
        starts = [r.line for r in rows if r.part == 0]
        if len(set(starts)) != len(starts):
            return False  # two rows can't both start the same line
        return cursor_line is None or min(lines) <= cursor_line <= max(lines)

    def _build_rows(self, absolute: dict[int, int], content: dict[int, Line], y_ref: float,
                    b: float, origin: float, cw: float, last_slot: int) -> list[Row]:
        known = sorted(absolute)
        first_slot = min(min(content, default=known[0]), known[0])
        wrap_x = origin + self.wrap_indicator_width * cw
        rows: list[Row] = []

        def visible_cols(k: int, content_x: float) -> int | None:
            line = content.get(k)
            if line is None:
                return 0
            words = [w for w in line.words if w.box.x >= content_x - cw / 2]
            if not words:
                return 0
            # start column of the last word (rounding a word start is reliable)
            # plus its length; ink edges at the end of a glyph are not
            last = max(words, key=lambda w: w.box.x)
            return max(0, round((last.box.x - content_x) / cw) + len(last.text))

        for k in range(first_slot, last_slot + 1):
            y = y_ref + k * b
            if k in absolute:
                rows.append(Row(y, absolute[k], 0, 0, origin, visible_cols(k, origin)))
                continue
            prev = rows[-1] if rows else None
            nxt = next((s for s in known if s > k), None)
            if prev is None:
                # above the first number: count back from it (assume no wrapping)
                line_no = absolute[known[0]] - (known[0] - k)
                rows.append(Row(y, line_no, 0, 0, origin, visible_cols(k, origin)))
                continue
            if nxt is not None:
                new_lines_left = absolute[nxt] - prev.line - 1
                slots_left = nxt - k
                if new_lines_left >= slots_left:
                    continuation = False        # number misread or empty line
                elif new_lines_left <= 0:
                    continuation = True         # no room for another line
                else:
                    continuation = k in content  # text without a number → wrapped row
            else:
                # below the last number: wrapped if the text starts after the wrap indicator
                line = content.get(k)
                continuation = line is not None and line.words[0].box.x > wrap_x - cw / 2 \
                    and (prev.cols or 0) > 0
            if continuation:
                start = prev.start_col + (prev.cols or 0) + 1  # +1: the space at the break
                rows.append(Row(y, prev.line, prev.part + 1, start, wrap_x, visible_cols(k, wrap_x)))
            else:
                rows.append(Row(y, prev.line + 1, 0, 0, origin, visible_cols(k, origin)))

        # rows outside the numbered area without any text are past the end of the
        # file (or above its start) and don't belong to a line
        numbered_y = {y_ref + k * b for k in known}
        while rows and rows[-1].y not in numbered_y and not rows[-1].cols:
            rows.pop()
        while rows and rows[0].y not in numbered_y and not rows[0].cols:
            rows.pop(0)
        return rows

    # --- placing diagnostics ---------------------------------------------

    def locate(self, view: EditorView, diagnostic: Diagnostic) -> Box | None:
        parts = view.rows_of(diagnostic.line + 1)  # LSP lines are 0-based
        if not parts:
            return None  # scrolled out of view
        if diagnostic.visual_start is not None:
            start = diagnostic.visual_start
            end = diagnostic.visual_end if diagnostic.visual_end is not None else start + 1
        else:
            start = diagnostic.start_col
            end = diagnostic.end_col if diagnostic.end_line == diagnostic.line else start + 1
        width = max(1, end - start)

        row = parts[0]
        for p in parts:
            if p.start_col <= start:
                row = p
        col_in_row = start - row.start_col
        if row is not parts[-1] and row.cols:
            width = max(1, min(width, row.cols - col_in_row))  # clip at the wrap
        x = row.content_x + col_in_row * view.char_width
        return Box(round(x), round(row.y), round(width * view.char_width), view.text_height)
