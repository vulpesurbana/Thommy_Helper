"""LSP proxy between an editor (e.g. Helix) and a language server.

Starts the real language server and passes every byte through unchanged in
both directions. On the way back it reads ``textDocument/publishDiagnostics``
notifications and stores them for the checker service.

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


def _pump_raw(src: BinaryIO, dst: BinaryIO) -> None:
    """Editor → server: copy bytes as they come."""
    try:
        while chunk := src.read1(65536) if hasattr(src, "read1") else src.read(65536):
            dst.write(chunk)
            dst.flush()
    except (BrokenPipeError, ValueError):
        pass
    finally:
        try:
            dst.close()
        except OSError:
            pass


def _pump_messages(src: BinaryIO, dst: BinaryIO, on_message: Callable[[dict], None]) -> None:
    """Server → editor: forward message by message and inspect each one."""
    while (msg := read_message(src)) is not None:
        raw, body = msg
        dst.write(raw)
        dst.flush()
        try:
            on_message(json.loads(body))
        except Exception:  # never let inspection break the editor connection
            pass


def run(command: list[str], store: DiagnosticsStore | None = None,
        stdin: BinaryIO | None = None, stdout: BinaryIO | None = None) -> int:
    store = store or DiagnosticsStore()
    stdin = stdin or sys.stdin.buffer
    stdout = stdout or sys.stdout.buffer
    server_name = Path(command[0]).name

    def on_message(msg: dict) -> None:
        if msg.get("method") == "textDocument/publishDiagnostics":
            store.publish(server_name, msg.get("params", {}))

    proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    to_server = threading.Thread(target=_pump_raw, args=(stdin, proc.stdin), daemon=True)
    to_server.start()
    _pump_messages(proc.stdout, stdout, on_message)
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
