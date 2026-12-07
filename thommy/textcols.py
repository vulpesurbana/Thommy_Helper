"""Converting LSP positions to visible terminal columns.

Language servers count characters in a position encoding (UTF-16 by default,
or UTF-8/UTF-32 if negotiated). A terminal shows a tab as several columns and
wide characters (CJK, most emoji) as two. To place a diagnostic on screen we
need the visible column, so we convert using the document's text.
"""

from __future__ import annotations

import unicodedata


def _units(ch: str, encoding: str) -> int:
    if encoding == "utf-8":
        return len(ch.encode("utf-8"))
    if encoding == "utf-32":
        return 1
    return 2 if ord(ch) > 0xFFFF else 1  # utf-16


def index_from_position(line: str, character: int, encoding: str = "utf-16") -> int:
    """String index in ``line`` for an LSP character offset."""
    units = 0
    for i, ch in enumerate(line):
        if units >= character:
            return i
        units += _units(ch, encoding)
    return len(line)


def char_width(ch: str) -> int:
    """Number of terminal cells a character occupies."""
    if unicodedata.combining(ch) or unicodedata.category(ch) in ("Mn", "Me", "Cf"):
        return 0
    if unicodedata.east_asian_width(ch) in ("W", "F"):
        return 2
    return 1


def visual_column(line: str, index: int, tab_width: int = 4) -> int:
    """Visible column of string index ``index`` in ``line``."""
    col = 0
    for ch in line[:index]:
        if ch == "\t":
            col += tab_width - col % tab_width
        else:
            col += char_width(ch)
    return col


def offset_from_position(text: str, line: int, character: int, encoding: str = "utf-16") -> int:
    """Offset into the whole document for an LSP position."""
    lines = text.split("\n")
    line = min(line, len(lines) - 1)
    start = sum(len(l) + 1 for l in lines[:line])
    return start + index_from_position(lines[line], character, encoding)


def apply_change(text: str, change: dict, encoding: str = "utf-16") -> str:
    """Apply one ``TextDocumentContentChangeEvent`` (full or incremental)."""
    if "range" not in change:
        return change.get("text", "")
    r = change["range"]
    start = offset_from_position(text, r["start"]["line"], r["start"]["character"], encoding)
    end = offset_from_position(text, r["end"]["line"], r["end"]["character"], encoding)
    return text[:start] + change.get("text", "") + text[end:]
