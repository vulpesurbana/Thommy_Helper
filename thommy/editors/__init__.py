"""Editor profiles.

An editor profile recognizes its editor in the OCR result and places
language server diagnostics on screen. Add support for another editor by
writing a class with the same two methods and registering it in
``build_profiles``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from PIL import Image

from ..diagnostics import Diagnostic
from ..ocr import Box, Line


@dataclass
class Row:
    """One screen row of the editor's text area."""
    y: float
    line: int              # 1-based line number in the document
    part: int = 0          # 0 = first row of the line, 1+ = soft-wrap continuation
    start_col: int = 0     # visible column of the line at which this row starts
    content_x: float = 0   # x where this row's text starts
    cols: int | None = None  # visible columns shown on this row (None = unknown)


@dataclass
class EditorView:
    """What a profile found on screen."""
    editor: str
    file: str                          # file name/path as shown by the editor
    rows: list[Row] = field(default_factory=list)
    text_height: int = 0
    char_width: float = 0
    skip_text_check: bool = True
    line_numbers: str = "absolute"     # how the gutter was read

    @property
    def first_line(self) -> int:
        return min(r.line for r in self.rows)

    @property
    def last_line(self) -> int:
        return max(r.line for r in self.rows)

    def rows_of(self, line: int) -> list[Row]:
        return sorted((r for r in self.rows if r.line == line), key=lambda r: r.part)


class EditorProfile(Protocol):
    name: str

    def detect(self, lines: list[Line], image: Image.Image | None = None,
               offset: tuple[int, int] = (0, 0)) -> EditorView | None: ...

    def locate(self, view: EditorView, diagnostic: Diagnostic) -> Box | None: ...


def build_profiles(config: dict) -> list[EditorProfile]:
    from .helix import HelixProfile

    profiles: list[EditorProfile] = []
    helix = config["editors"]["helix"]
    if helix.get("enabled", True):
        profiles.append(HelixProfile(helix))
    return profiles
