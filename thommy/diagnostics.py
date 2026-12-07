"""Shared store for language server diagnostics.

The LSP proxy writes the latest diagnostics per document here; the checker
service reads them. One JSON file per document under the state directory,
so several editors and language servers can run at the same time.
"""

from __future__ import annotations

import difflib
import hashlib
import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urlparse

from . import textcols


def default_dir() -> Path:
    if override := os.environ.get("THOMMY_DIAGNOSTICS_DIR"):
        return Path(override)
    base = os.environ.get("XDG_RUNTIME_DIR") or tempfile.gettempdir()
    return Path(base) / "thommy-helper" / "diagnostics"


@dataclass
class Diagnostic:
    path: str        # file system path of the document
    line: int        # 0-based, as in LSP
    start_col: int   # 0-based character offset
    end_line: int
    end_col: int
    message: str
    severity: int    # 1 error, 2 warning, 3 info, 4 hint
    source: str      # e.g. "rust-analyzer", "typos", "Harper"
    server: str      # name of the language server command
    # visible terminal columns (tabs expanded, wide characters counted twice);
    # None if the proxy didn't know the document text
    visual_start: int | None = None
    visual_end: int | None = None
    text: str = ""   # the faulty text, if known
    code: str = ""   # the server's rule code, e.g. Harper's "SpellCheck"


def uri_to_path(uri: str) -> str:
    parsed = urlparse(uri)
    return unquote(parsed.path) if parsed.scheme == "file" else uri


class DiagnosticsStore:
    def __init__(self, directory: Path | None = None):
        self.directory = directory or default_dir()

    def _file(self, server: str, uri: str) -> Path:
        key = hashlib.sha1(f"{server}\0{uri}".encode()).hexdigest()[:16]
        return self.directory / f"{key}.json"

    def publish(self, server: str, params: dict, document: str | None = None,
                encoding: str = "utf-16", tab_width: int = 4) -> None:
        """Store a ``textDocument/publishDiagnostics`` notification.

        With the ``document`` text, columns are converted to visible terminal
        columns (see ``textcols``), and the faulty text is stored too.
        """
        uri = params.get("uri", "")
        path = uri_to_path(uri)
        lines = document.split("\n") if document is not None else None
        items = []
        for d in params.get("diagnostics", []):
            r = d.get("range", {})
            s, e = r.get("start", {}), r.get("end", {})
            diag = Diagnostic(
                path=path,
                line=s.get("line", 0), start_col=s.get("character", 0),
                end_line=e.get("line", 0), end_col=e.get("character", 0),
                message=d.get("message", ""),
                severity=d.get("severity", 1),
                source=str(d.get("source") or server),
                server=server,
                code=str(d.get("code") or ""),
            )
            if lines is not None and diag.line < len(lines):
                text_line = lines[diag.line]
                i1 = textcols.index_from_position(text_line, diag.start_col, encoding)
                i2 = (textcols.index_from_position(text_line, diag.end_col, encoding)
                      if diag.end_line == diag.line else len(text_line))
                diag.visual_start = textcols.visual_column(text_line, i1, tab_width)
                diag.visual_end = textcols.visual_column(text_line, i2, tab_width)
                diag.text = text_line[i1:i2]
            items.append(diag.__dict__)
        self.directory.mkdir(parents=True, exist_ok=True)
        target = self._file(server, uri)
        tmp = target.with_suffix(".tmp")
        tmp.write_text(json.dumps({"uri": uri, "server": server, "diagnostics": items}))
        tmp.replace(target)  # atomic, readers never see half a file

    def all(self) -> list[Diagnostic]:
        if not self.directory.exists():
            return []
        result = []
        for f in self.directory.glob("*.json"):
            try:
                data = json.loads(f.read_text())
            except (OSError, json.JSONDecodeError):
                continue
            result += [Diagnostic(**d) for d in data.get("diagnostics", [])]
        return result

    def for_path(self, path_suffix: str) -> list[Diagnostic]:
        """All diagnostics of documents whose path ends with ``path_suffix``."""
        suffix = "/" + path_suffix.lstrip("./")
        return [d for d in self.all() if ("/" + d.path.lstrip("/")).endswith(suffix)]

    def for_file(self, shown_name: str, min_ratio: float = 0.8) -> list[Diagnostic]:
        """Diagnostics for a file name as read from the screen.

        Tries an exact path match first. OCR may misread a character or two
        (e.g. "sre/stats.py"), so it falls back to the most similar path.
        """
        exact = self.for_path(shown_name)
        if exact:
            return exact
        diagnostics = self.all()
        shown = shown_name.lstrip("./_")
        best, best_ratio = None, min_ratio
        for path in {d.path for d in diagnostics}:
            tail = "/".join(path.split("/")[-(shown.count("/") + 1):])
            ratio = difflib.SequenceMatcher(None, shown, tail).ratio()
            if ratio >= best_ratio:
                best, best_ratio = path, ratio
        return [d for d in diagnostics if d.path == best]
