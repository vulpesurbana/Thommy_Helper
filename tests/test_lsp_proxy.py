import io
import json
import sys
import textwrap

from thommy.diagnostics import DiagnosticsStore
from thommy.lsp_proxy import run

FAKE_SERVER = textwrap.dedent('''
    import json, sys
    def send(obj):
        body = json.dumps(obj).encode()
        sys.stdout.buffer.write(b"Content-Length: %d\\r\\n\\r\\n" % len(body) + body)
        sys.stdout.buffer.flush()
    # read one request from the editor, answer it, then publish diagnostics
    header = b""
    while not header.endswith(b"\\r\\n\\r\\n"):
        header += sys.stdin.buffer.read(1)
    length = int(header.split(b":")[1].strip())
    req = json.loads(sys.stdin.buffer.read(length))
    send({"jsonrpc": "2.0", "id": req["id"], "result": {"capabilities": {}}})
    send({"jsonrpc": "2.0", "method": "textDocument/publishDiagnostics", "params": {
        "uri": "file:///home/thommy/project/src/main.py",
        "diagnostics": [{"range": {"start": {"line": 12, "character": 28},
                                   "end": {"line": 12, "character": 33}},
                         "severity": 1, "source": "pyright",
                         "message": "\\"valus\\" is not defined"}]}})
''')


def frame(obj):
    body = json.dumps(obj).encode()
    return b"Content-Length: %d\r\n\r\n" % len(body) + body


def test_proxy_forwards_everything_and_stores_diagnostics(tmp_path):
    server = tmp_path / "fake_server.py"
    server.write_text(FAKE_SERVER)
    store = DiagnosticsStore(tmp_path / "diag")
    editor_in = io.BytesIO(frame({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}))
    editor_out = io.BytesIO()

    code = run([sys.executable, str(server)], store, stdin=editor_in, stdout=editor_out)

    assert code == 0
    out = editor_out.getvalue()
    assert out.count(b"Content-Length") == 2          # both messages reached the editor
    assert b'"capabilities"' in out and b"publishDiagnostics" in out

    diags = store.for_path("src/main.py")
    assert len(diags) == 1
    d = diags[0]
    assert (d.line, d.start_col, d.end_col, d.source) == (12, 28, 33, "pyright")
    assert store.for_path("other.py") == []
