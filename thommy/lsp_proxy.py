"""LSP proxy between an editor (e.g. Helix) and a language server.

Starts the real language server and passes every message through unchanged
in both directions. Along the way it

- keeps a copy of each open document (``didOpen``/``didChange``/``didClose``),
- remembers the negotiated position encoding (``initialize`` response),
- stores ``textDocument/publishDiagnostics`` for the checker service, with
  columns converted to visible terminal columns (tabs, wide characters).

Use it in Helix's ``languages.toml`` in place of the language server:

    [language-server.rust-analyzer]
    command = "thommy-lsp-proxy"
    args = ["rust-analyzer"]
"""

from __future__ import annotations

import json
import subprocess
import sys
import threading
from pathlib import Path
from typing import BinaryIO, Callable

from . import config as config_module
from . import textcols
from .diagnostics import DiagnosticsStore


def read_message(stream: BinaryIO) -> tuple[bytes, bytes] | None:
    """Read one LSP message. Returns (raw bytes incl. headers, body) or None at EOF."""
    header = b""
    while not header.endswith(b"\r\n\r\n"):
        ch = stream.read(1)
        if not ch:
            return None
        header += ch
    length = 0
    for line in header.split(b"\r\n"):
        name, _, value = line.partition(b":")
        if name.strip().lower() == b"content-length":
            length = int(value.strip())
    body = b""
    while len(body) < length:
        chunk = stream.read(length - len(body))
        if not chunk:
            return None
        body += chunk
    return header + body, body


def _pump(src: BinaryIO, dst: BinaryIO, on_message: Callable[[dict], None],
          close_dst: bool = False) -> None:
    """Forward message by message and inspect each one."""
    try:
        while (msg := read_message(src)) is not None:
            raw, body = msg
            # inspect first, so e.g. a document change is known before the
            # server can answer it with new diagnostics
            try:
                on_message(json.loads(body))
            except Exception:  # never let inspection break the connection
                pass
            dst.write(raw)
            dst.flush()
    except (BrokenPipeError, ValueError, OSError):
        pass
    finally:
        if close_dst:
            try:
                dst.close()
            except OSError:
                pass


class Session:
    """What the proxy knows about one editor ↔ server connection."""

    def __init__(self, server_name: str, store: DiagnosticsStore, tab_width: int = 4):
        self.server_name = server_name
        self.store = store
        self.tab_width = tab_width
        self.encoding = "utf-16"           # LSP default until negotiated
        self.documents: dict[str, str] = {}
        self.initialize_id = None
        self.lock = threading.Lock()

    def from_editor(self, msg: dict) -> None:
        method = msg.get("method")
        params = msg.get("params") or {}
        with self.lock:
            if method == "initialize":
                self.initialize_id = msg.get("id")
            elif method == "textDocument/didOpen":
                doc = params["textDocument"]
                self.documents[doc["uri"]] = doc.get("text", "")
            elif method == "textDocument/didChange":
                uri = params["textDocument"]["uri"]
                text = self.documents.get(uri, "")
                for change in params.get("contentChanges", []):
                    text = textcols.apply_change(text, change, self.encoding)
                self.documents[uri] = text
            elif method == "textDocument/didClose":
                self.documents.pop(params["textDocument"]["uri"], None)

    def from_server(self, msg: dict) -> None:
        with self.lock:
            if "id" in msg and msg.get("id") == self.initialize_id and "result" in msg:
                caps = (msg.get("result") or {}).get("capabilities", {})
                self.encoding = caps.get("positionEncoding", "utf-16")
            elif msg.get("method") == "textDocument/publishDiagnostics":
                params = msg.get("params", {})
                self.store.publish(self.server_name, params,
                                   document=self.documents.get(params.get("uri", "")),
                                   encoding=self.encoding, tab_width=self.tab_width)


def run(command: list[str], store: DiagnosticsStore | None = None,
        stdin: BinaryIO | None = None, stdout: BinaryIO | None = None,
        tab_width: int | None = None) -> int:
    store = store or DiagnosticsStore()
    stdin = stdin or sys.stdin.buffer
    stdout = stdout or sys.stdout.buffer
    if tab_width is None:
        tab_width = config_module.load()["editors"]["helix"].get("tab_width", 4)
    session = Session(Path(command[0]).name, store, tab_width)

    proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    to_server = threading.Thread(target=_pump, args=(stdin, proc.stdin, session.from_editor, True),
                                 daemon=True)
    to_server.start()
    _pump(proc.stdout, stdout, session.from_server)
    return proc.wait()


def main() -> int:
    args = sys.argv[1:]
    if args and args[0] == "--":
        args = args[1:]
    if not args:
        print("usage: thommy-lsp-proxy LANGUAGE_SERVER [ARGS...]", file=sys.stderr)
        return 2
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
