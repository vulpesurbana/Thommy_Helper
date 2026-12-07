import io
import json
import sys
import textwrap

from thommy import textcols
from thommy.diagnostics import DiagnosticsStore
from thommy.lsp_proxy import run


def test_visual_columns_expand_tabs_and_wide_characters():
    line = "\tx = '日本' + y"
    i = line.index("y")
    # tab → 4 columns, each CJK character → 2 columns
    assert textcols.visual_column(line, i, tab_width=4) == 4 + len("x = '") + 4 + len("' + ")
    assert textcols.visual_column("a\tb", 2, tab_width=4) == 4
    assert textcols.visual_column("éx", 2) == 1  # combining accent takes no cell


def test_position_encodings():
    line = "a😀b"  # emoji = 2 UTF-16 units, 4 UTF-8 bytes, 1 UTF-32 unit
    assert textcols.index_from_position(line, 3, "utf-16") == 2
    assert textcols.index_from_position(line, 5, "utf-8") == 2
    assert textcols.index_from_position(line, 2, "utf-32") == 2


def test_incremental_changes():
    text = "hello\nworld\n"
    text = textcols.apply_change(text, {"range": {"start": {"line": 1, "character": 0},
                                                  "end": {"line": 1, "character": 5}},
                                        "text": "there"})
    assert text == "hello\nthere\n"
    assert textcols.apply_change(text, {"text": "new"}) == "new"


FAKE_SERVER = textwrap.dedent('''
    import json, sys
    def read():
        header = b""
        while not header.endswith(b"\\r\\n\\r\\n"):
            c = sys.stdin.buffer.read(1)
            if not c: return None
            header += c
        return json.loads(sys.stdin.buffer.read(int(header.split(b":")[1].strip())))
    def send(obj):
        body = json.dumps(obj).encode()
        sys.stdout.buffer.write(b"Content-Length: %d\\r\\n\\r\\n" % len(body) + body)
        sys.stdout.buffer.flush()
    init = read()
    send({"jsonrpc": "2.0", "id": init["id"], "result": {"capabilities": {"positionEncoding": "utf-8"}}})
    read(); read()   # didOpen, didChange
    # "valus" after a tab and two CJK characters; utf-8 offsets: tab=1, each CJK=3 bytes
    send({"jsonrpc": "2.0", "method": "textDocument/publishDiagnostics", "params": {
        "uri": "file:///p/a.py", "diagnostics": [{"range": {
            "start": {"line": 1, "character": 1 + 6 + 3}, "end": {"line": 1, "character": 15}},
            "message": "undefined"}]}})
''')


def frame(obj):
    body = json.dumps(obj).encode()
    return b"Content-Length: %d\r\n\r\n" % len(body) + body


def test_proxy_converts_diagnostics_to_visible_columns(tmp_path):
    server = tmp_path / "server.py"
    server.write_text(FAKE_SERVER)
    editor = io.BytesIO(
        frame({"jsonrpc": "2.0", "id": 7, "method": "initialize", "params": {}})
        + frame({"jsonrpc": "2.0", "method": "textDocument/didOpen", "params": {"textDocument": {
            "uri": "file:///p/a.py", "languageId": "python", "version": 1, "text": "first\nold"}}})
        + frame({"jsonrpc": "2.0", "method": "textDocument/didChange", "params": {
            "textDocument": {"uri": "file:///p/a.py", "version": 2},
            "contentChanges": [{"range": {"start": {"line": 1, "character": 0},
                                          "end": {"line": 1, "character": 3}},
                                "text": "\t日本 = valus"}]}})
    )
    store = DiagnosticsStore(tmp_path / "d")
    assert run([sys.executable, str(server)], store, stdin=editor, stdout=io.BytesIO(),
               tab_width=4) == 0

    (d,) = store.for_path("a.py")
    assert d.text == "valus"
    # tab → col 4, "日本" → 4 columns, " = " → 3 columns
    assert (d.visual_start, d.visual_end) == (4 + 4 + 3, 4 + 4 + 3 + 5)
