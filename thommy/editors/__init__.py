"""Editor profiles.

An editor profile recognizes its editor in the OCR result and places
language server diagnostics on screen. Add support for another editor by
writing a class with the same two methods and registering it in
``build_profiles``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from PIL import Image

from ..diagnostics import Diagnostic
from ..ocr import Box, Line


@dataclass
class EditorView:
    """What a profile found on screen."""
    editor: str
    file: str              # file name/path as shown by the editor
    first_line: int        # first visible line number (1-based)
    last_line: int         # last visible line number
    row_y0: float          # y of line number 0 (linear fit: y = row_y0 + n * row_height)
    row_height: float
    text_height: int
    text_origin_x: float   # x where column 0 starts
    char_width: float
    skip_text_check: bool = True

    def row_y(self, line_no: int) -> float:
        return self.row_y0 + line_no * self.row_height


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
