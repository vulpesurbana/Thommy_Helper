from PIL import Image, ImageDraw, ImageFont

from thommy import config, ocr
from thommy.diagnostics import Diagnostic
from thommy.editors.helix import HelixProfile

MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

CODE = [
    "def average(values):",
    "    total = sum(values)",
    "    return total / len(valus)",
    "",
    "print(average([1, 2, 3]))",
]
FIRST_LINE = 11


def helix_screenshot(size=16):
    """Mimics Helix's default look: line numbers, spacer + diff gutter, status line."""
    font = ImageFont.truetype(MONO, size)
    cw = font.getlength("x")
    lh = size + 6
    image = Image.new("RGB", (720, lh * (len(CODE) + 3)), (40, 42, 54))
    d = ImageDraw.Draw(image)
    gutter = 1  # diagnostics gutter column
    width = len(str(FIRST_LINE + len(CODE)))
    for i, text in enumerate(CODE):
        y = 6 + i * lh
        num = str(FIRST_LINE + i).rjust(width)
        d.text((cw * gutter, y), num, font=font, fill=(98, 114, 164))
        d.text((cw * (gutter + width + 2), y), text, font=font, fill=(235, 235, 235))
    status_y = 6 + (len(CODE) + 1) * lh
    d.rectangle([0, status_y - 3, image.width, status_y + lh - 3], fill=(60, 62, 80))
    d.text((cw, status_y), " NOR   src/stats.py              12:5 ", font=font, fill=(235, 235, 235))
    origin = cw * (gutter + width + 2)
    return image, origin, cw, lh


def diag(line, start, end):
    return Diagnostic("/home/t/project/src/stats.py", line, start, line, end,
                      'name "valus" is not defined', 1, "pyright", "pyright")


def test_detects_helix_and_places_diagnostic_on_the_word():
    image, origin, cw, lh = helix_screenshot()
    lines = ocr.recognize(image)
    profile = HelixProfile(config.DEFAULTS["editors"]["helix"])
    view = profile.detect(lines, image)

    assert view is not None and view.file == "src/stats.py"
    assert (view.first_line, view.last_line) == (11, 15)
    assert abs(view.char_width - cw) < 1
    assert abs(view.text_origin_x - origin) < cw / 2

    # "valus" on line 13 (0-based 12), columns 24..29
    col = CODE[2].index("valus")
    box = profile.locate(view, diag(12, col, col + 5))
    expected_x = origin + col * cw
    assert abs(box.x - expected_x) < cw / 2
    assert abs(box.w - 5 * cw) < cw
    row_y = 6 + 2 * lh
    assert row_y - 4 <= box.y <= row_y + 6


def test_invisible_line_and_plain_text_are_ignored():
    image, *_ = helix_screenshot()
    profile = HelixProfile(config.DEFAULTS["editors"]["helix"])
    view = profile.detect(ocr.recognize(image), image)
    assert profile.locate(view, diag(200, 0, 3)) is None

    plain = Image.new("RGB", (500, 80), "white")
    ImageDraw.Draw(plain).text((10, 20), "Just a normal sentence.", fill="black",
                               font=ImageFont.truetype(MONO, 16))
    assert profile.detect(ocr.recognize(plain), plain) is None


def test_user_config_overrides_defaults(tmp_path):
    path = tmp_path / "config.toml"
    path.write_text('[editors.helix]\ngutter_after_numbers = 3\n[sources]\nmylinter = "style"\n')
    cfg = config.load(path)
    assert cfg["editors"]["helix"]["gutter_after_numbers"] == 3
    assert cfg["editors"]["helix"]["mode_names"] == ["NOR", "INS", "SEL"]  # default kept
    assert cfg["sources"]["mylinter"] == "style" and cfg["sources"]["typos"] == "spelling"


import pytest

from thommy.diagnostics import DiagnosticsStore
from thommy.service import CheckerService


@pytest.mark.parametrize("size", [11, 13, 14, 16, 20, 28])
def test_works_across_terminal_font_sizes(size):
    image, origin, cw, lh = helix_screenshot(size)
    profile = HelixProfile(config.DEFAULTS["editors"]["helix"])
    view = profile.detect(ocr.recognize(image), image)
    assert view is not None and (view.first_line, view.last_line) == (11, 15)
    col = CODE[2].index("valus")
    box = profile.locate(view, diag(12, col, col + 5))
    assert abs(box.x - (origin + col * cw)) < cw / 2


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
    image, origin, cw, lh = helix_screenshot()
    service = CheckerService(config=config.load(tmp_path / "none.toml"),
                             checker=FailingChecker(), store=store)

    issues = sorted(service.check_image(image), key=lambda i: i.box.y)

    assert [(i.kind, i.animal) for i in issues] == [("spelling", "otter"), ("code", "raccoon")]
    assert abs(issues[1].box.x - (origin + col * cw)) < cw / 2


def test_misread_file_name_still_finds_diagnostics(tmp_path):
    store = DiagnosticsStore(tmp_path)
    store.publish("pyright", {"uri": "file:///home/t/project/src/stats.py", "diagnostics": [
        {"range": {"start": {"line": 0, "character": 0}, "end": {"line": 0, "character": 1}},
         "message": "x"}]})
    store.publish("pyright", {"uri": "file:///home/t/project/src/other.py", "diagnostics": []})
    assert len(store.for_file("sre/stats.py")) == 1
    assert store.for_file("totally/different.rs") == []
