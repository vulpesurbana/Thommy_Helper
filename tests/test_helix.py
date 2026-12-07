import pytest
from PIL import Image, ImageDraw, ImageFont

from thommy import config, ocr
from thommy.diagnostics import Diagnostic, DiagnosticsStore
from thommy.editors.helix import HelixProfile
from thommy.service import CheckerService

from fonts import font

MONO = font("DejaVuSansMono.ttf")

CODE = [
    "def average(values):",
    "    total = sum(values)",
    "    return total / len(valus)",
    "",
    "print(average([1, 2, 3]))",
]
FIRST_LINE = 11


class Screen:
    """A rendered Helix-like screenshot plus the true position of every cell."""

    def __init__(self, image, cw, cells):
        self.image, self.cw, self.cells = image, cw, cells

    def xy(self, line, col):
        """Screen position of visible column ``col`` of document line ``line`` (1-based)."""
        return self.cells[(line, col)]


def helix_screenshot(size=16, code=CODE, first=FIRST_LINE, relative=False, cursor=13,
                     wrap_at=None, tab_width=4):
    """Mimics Helix's default look: gutter with line numbers, spacer + diff gutter,
    optional relative numbers and soft wrap (``↪ `` indicator), and a status line."""
    font = ImageFont.truetype(MONO, size)
    cw = font.getlength("x")
    lh = size + 6
    shown = [l.expandtabs(tab_width) for l in code]

    # split into screen rows (soft wrap at the last space before wrap_at)
    rows = []  # (line number, part, text, start col)
    for i, text in enumerate(shown):
        n, part, start = first + i, 0, 0
        while wrap_at and len(text) - start > wrap_at - (2 if part else 0):
            limit = start + wrap_at - (2 if part else 0)
            brk = text.rfind(" ", start, limit)
            brk = brk if brk > start else limit
            rows.append((n, part, text[start:brk], start))
            start, part = brk + 1, part + 1
        rows.append((n, part, text[start:], start))

    width = len(str(first + len(code)))
    gutter = 1
    origin = cw * (gutter + width + 2)
    image = Image.new("RGB", (round(origin + cw * 90), lh * (len(rows) + 3)), (40, 42, 54))
    d = ImageDraw.Draw(image)
    cells = {}
    for r, (n, part, text, start) in enumerate(rows):
        y = 6 + r * lh
        if part == 0:
            num = str(abs(n - cursor) if relative and n != cursor else n).rjust(width)
            d.text((cw * gutter, y), num, font=font, fill=(98, 114, 164))
            x0 = origin
        else:
            d.text((origin, y), "↪ ", font=font, fill=(98, 114, 164))
            x0 = origin + 2 * cw
        d.text((x0, y), text, font=font, fill=(235, 235, 235))
        for c in range(len(text) + 1):
            cells[(n, start + c)] = (x0 + c * cw, y)
    status_y = 6 + (len(rows) + 1) * lh
    d.rectangle([0, status_y - 3, image.width, status_y + lh - 3], fill=(60, 62, 80))
    d.text((cw, status_y), f" NOR   src/stats.py              {cursor}:5 ",
           font=font, fill=(235, 235, 235))
    return Screen(image, cw, cells)


def diag(line, start, end, **kw):
    return Diagnostic("/home/t/project/src/stats.py", line, start, line, end,
                      'name "valus" is not defined', 1, "pyright", "pyright", **kw)


def detect(screen, **options):
    profile = HelixProfile({**config.DEFAULTS["editors"]["helix"], **options})
    return profile, profile.detect(ocr.recognize(screen.image), screen.image)


def assert_at(box, screen, line, col, width):
    x, y = screen.xy(line, col)
    assert abs(box.x - x) < screen.cw / 2, (box, x)
    assert abs(box.w - width * screen.cw) < screen.cw, (box, width)
    assert y - 4 <= box.y <= y + 2 + box.h / 2, (box, y)


# --- default setup ------------------------------------------------------------

def test_detects_helix_and_places_diagnostic_on_the_word():
    screen = helix_screenshot()
    profile, view = detect(screen)
    assert view is not None and view.file == "src/stats.py"
    assert view.line_numbers == "absolute"
    assert (view.first_line, view.last_line) == (11, 15)
    assert abs(view.char_width - screen.cw) < 1

    col = CODE[2].index("valus")
    assert_at(profile.locate(view, diag(12, col, col + 5)), screen, 13, col, 5)


@pytest.mark.parametrize("size", [11, 13, 14, 16, 20, 28])
def test_works_across_terminal_font_sizes(size):
    screen = helix_screenshot(size)
    profile, view = detect(screen)
    assert view is not None and (view.first_line, view.last_line) == (11, 15)
    col = CODE[2].index("valus")
    assert_at(profile.locate(view, diag(12, col, col + 5)), screen, 13, col, 5)


def test_invisible_line_and_plain_text_are_ignored():
    profile, view = detect(helix_screenshot())
    assert profile.locate(view, diag(200, 0, 3)) is None

    plain = Image.new("RGB", (500, 80), "white")
    ImageDraw.Draw(plain).text((10, 20), "Just a normal sentence.", fill="black",
                               font=ImageFont.truetype(MONO, 16))
    assert profile.detect(ocr.recognize(plain), plain) is None


# --- relative line numbers ----------------------------------------------------

@pytest.mark.parametrize("cursor", [11, 13, 15])
def test_relative_line_numbers(cursor):
    screen = helix_screenshot(relative=True, cursor=cursor)
    profile, view = detect(screen)
    assert view is not None and view.line_numbers == "relative"
    assert (view.first_line, view.last_line) == (11, 15)
    col = CODE[2].index("valus")
    assert_at(profile.locate(view, diag(12, col, col + 5)), screen, 13, col, 5)
    assert_at(profile.locate(view, diag(14, 6, 13)), screen, 15, 6, 7)


def test_relative_line_numbers_can_be_forced():
    screen = helix_screenshot(relative=True, cursor=13)
    _, view = detect(screen, line_numbers="relative")
    assert view.line_numbers == "relative" and view.first_line == 11


# --- soft wrap ----------------------------------------------------------------

WRAP_CODE = [
    "def report(values):",
    "    message = 'the average of all the values is ' + str(average(valus)) + ' units'",
    "    print(message)",
    "    return message",
]


def test_soft_wrap_places_diagnostics_on_continuation_rows():
    screen = helix_screenshot(code=WRAP_CODE, first=20, cursor=21, wrap_at=40)
    profile, view = detect(screen)
    assert view is not None
    assert [r.part for r in view.rows_of(21)] == [0, 1, 2]
    assert (view.first_line, view.last_line) == (20, 23)

    line = WRAP_CODE[1]
    col = line.index("valus")                 # lies on a wrapped row
    assert_at(profile.locate(view, diag(20, col, col + 5)), screen, 21, col, 5)
    col = line.index("message")               # first row
    assert_at(profile.locate(view, diag(20, col, col + 7)), screen, 21, col, 7)
    # the lines after the wrapped one keep their numbers
    assert_at(profile.locate(view, diag(22, 4, 10)), screen, 23, 4, 6)


def test_soft_wrap_with_relative_numbers():
    screen = helix_screenshot(code=WRAP_CODE, first=20, cursor=22, wrap_at=40, relative=True)
    profile, view = detect(screen)
    assert view is not None and view.line_numbers == "relative"
    assert_at(profile.locate(view, diag(22, 4, 10)), screen, 23, 4, 6)
    col = WRAP_CODE[1].index("valus")
    assert_at(profile.locate(view, diag(20, col, col + 5)), screen, 21, col, 5)


# --- tabs and wide characters ---------------------------------------------------

def test_visual_columns_from_the_proxy_are_used():
    code = ["def f(values):", "\ttotal = sum(valus)", "\treturn total"]
    screen = helix_screenshot(code=code, first=1, cursor=1)
    profile, view = detect(screen)
    # LSP says character 13 (the tab counts as one); the proxy computed visible column 16
    box = profile.locate(view, diag(1, 13, 18, visual_start=16, visual_end=21))
    assert_at(box, screen, 2, 16, 5)


# --- whole service --------------------------------------------------------------

class FailingChecker:
    def check(self, text):
        raise AssertionError("LanguageTool must not check code in Helix")


def test_service_uses_lsp_diagnostics_for_helix(tmp_path):
    store = DiagnosticsStore(tmp_path)
    col = CODE[2].index("valus")
    store.publish("pyright", {"uri": "file:///home/t/project/src/stats.py", "diagnostics": [
        {"range": {"start": {"line": 12, "character": col}, "end": {"line": 12, "character": col + 5}},
         "severity": 1, "source": "Pyright", "message": '"valus" is not defined'},
        {"range": {"start": {"line": 10, "character": 4}, "end": {"line": 10, "character": 11}},
         "severity": 2, "source": "typos", "message": "`averge` should be `average`"},
        {"range": {"start": {"line": 11, "character": 4}, "end": {"line": 11, "character": 9}},
         "severity": 4, "source": "Pyright", "message": "hint, filtered out by default"},
    ]})
    screen = helix_screenshot()
    service = CheckerService(config=config.load(tmp_path / "none.toml"),
                             checker=FailingChecker(), store=store)

    issues = sorted(service.check_image(screen.image), key=lambda i: i.box.y)

    assert [(i.kind, i.animal) for i in issues] == [("spelling", "otter"), ("code", "raccoon")]
    assert_at(issues[1].box, screen, 13, col, 5)


def test_misread_file_name_still_finds_diagnostics(tmp_path):
    store = DiagnosticsStore(tmp_path)
    store.publish("pyright", {"uri": "file:///home/t/project/src/stats.py", "diagnostics": [
        {"range": {"start": {"line": 0, "character": 0}, "end": {"line": 0, "character": 1}},
         "message": "x"}]})
    store.publish("pyright", {"uri": "file:///home/t/project/src/other.py", "diagnostics": []})
    assert len(store.for_file("sre/stats.py")) == 1
    assert store.for_file("totally/different.rs") == []


def test_user_config_overrides_defaults(tmp_path):
    path = tmp_path / "config.toml"
    path.write_text('[editors.helix]\ngutter_after_numbers = 3\n[sources]\nmylinter = "style"\n')
    cfg = config.load(path)
    assert cfg["editors"]["helix"]["gutter_after_numbers"] == 3
    assert cfg["editors"]["helix"]["mode_names"] == ["NOR", "INS", "SEL"]  # default kept
    assert cfg["sources"]["mylinter"] == "style" and cfg["sources"]["typos"] == "spelling"


@pytest.mark.parametrize("size", [11, 14, 20, 28])
@pytest.mark.parametrize("relative,cursor", [(False, 21), (True, 20), (True, 22)])
def test_soft_wrap_and_numbering_across_font_sizes(size, relative, cursor):
    screen = helix_screenshot(size, code=WRAP_CODE, first=20, cursor=cursor,
                              wrap_at=40, relative=relative)
    profile, view = detect(screen)
    assert view is not None
    col = WRAP_CODE[1].index("valus")
    assert_at(profile.locate(view, diag(20, col, col + 5)), screen, 21, col, 5)
    assert_at(profile.locate(view, diag(22, 4, 10)), screen, 23, 4, 6)


START_CODE = ["import math", "", "def average(values):", "    total = sum(values)",
              "    return total / len(valus)", "", "print(average([1, 2, 3]))"]


@pytest.mark.parametrize("size", [11, 16, 24])
@pytest.mark.parametrize("relative,cursor", [(False, 1), (True, 1), (True, 4)])
def test_single_digit_line_numbers_at_the_start_of_a_file(size, relative, cursor):
    """Tesseract tends to drop single digits; the gutter is read a second time."""
    screen = helix_screenshot(size, code=START_CODE, first=1, cursor=cursor, relative=relative)
    profile, view = detect(screen)
    assert view is not None and view.first_line == 1
    col = START_CODE[4].index("valus")
    assert_at(profile.locate(view, diag(4, col, col + 5)), screen, 5, col, 5)
    assert_at(profile.locate(view, diag(0, 0, 6)), screen, 1, 0, 6)
