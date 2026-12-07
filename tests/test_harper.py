import json
import re
import stat
import sys
import textwrap

from thommy import config, language
from thommy.checkers import HarperChecker, LanguageRouter, Match, build_text_checker
from thommy.diagnostics import DiagnosticsStore
from thommy.service import CheckerService

# Stand-in for harper-cli. Its output follows harper-cli/src/lint.rs (JsonFileResult/JsonLint):
# a list of file results, character spans, and exit status 1 when lints were found.
FAKE_HARPER = textwrap.dedent('''\
    #!{python}
    import json, re, sys
    assert sys.argv[1:4] == ["lint", "--format", "json"], sys.argv
    text = sys.stdin.read()
    rules = {{"rivr": ("SpellCheck", "Spelling", "Did you mean “river”?", ["river"]),
             "plays": ("AgreementCheck", "Agreement", "Use “play” with plural subjects.", ["play"])}}
    lints = []
    for word, (rule, kind, msg, sugg) in rules.items():
        for m in re.finditer(r"\\b%s\\b" % word, text):
            lints.append({{"rule": rule, "kind": kind,
                          "span": {{"char_start": m.start(), "char_end": m.end()}},
                          "line": text.count("\\n", 0, m.start()) + 1, "column": 1,
                          "message": msg, "priority": 31, "suggestions": sugg,
                          "matched_text": word}})
    print(json.dumps([{{"file": "<stdin>", "lint_count": len(lints), "lints": lints}}], indent=2))
    sys.exit(1 if lints else 0)
''')


def fake_harper(tmp_path):
    path = tmp_path / "harper-cli"
    path.write_text(FAKE_HARPER.format(python=sys.executable))
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return str(path)


class RecordingChecker:
    def __init__(self):
        self.texts = []

    def check(self, text):
        self.texts.append(text)
        return [Match(m.start(), 7, "Tippfehler", "spelling", ["schwimmt"])
                for m in re.finditer("schwimt", text)]


def test_harper_checker_reads_harper_cli_json(tmp_path):
    harper = HarperChecker(fake_harper(tmp_path))
    text = "Today is nice.\nThe otter swims in the rivr.\nThe children plays."
    matches = harper.check(text)
    assert [(text[m.start:m.start + m.length], m.kind) for m in matches] == [
        ("rivr", "spelling"), ("plays", "grammar")]
    assert matches[0].suggestions == ["river"]
    assert harper.check("Everything is fine here.") == []


def test_language_detection():
    assert language.detect("Der Otter schwimmt im Fluss und ist glücklich.") == "de"
    assert language.detect("The otter swims in the river and is happy.") == "en"
    runs = language.detect_lines("Hallo, wie geht es dir?\nOK\nThe otter is here.\nAnd it swims.")
    assert [(lang, chunk) for lang, _, chunk in runs] == [
        ("de", "Hallo, wie geht es dir?\nOK"), ("en", "The otter is here.\nAnd it swims.")]


def test_router_sends_each_language_to_its_checker(tmp_path):
    german = RecordingChecker()
    router = LanguageRouter({"de": german, "en": HarperChecker(fake_harper(tmp_path))})
    text = "Der Otter schwimt im Fluss, das ist schön.\nThe otter swims in the rivr and it is fine."
    matches = sorted(router.check(text), key=lambda m: m.start)

    assert [text[m.start:m.start + m.length] for m in matches] == ["schwimt", "rivr"]
    assert german.texts == ["Der Otter schwimt im Fluss, das ist schön."]


def test_text_checker_from_config_falls_back_without_harper(tmp_path):
    cfg = config.load(tmp_path / "none.toml")
    cfg["harper"]["command"] = str(tmp_path / "not-installed")
    from thommy.checkers import LanguageToolChecker
    assert isinstance(build_text_checker(cfg), LanguageToolChecker)

    cfg["harper"]["command"] = fake_harper(tmp_path)
    router = build_text_checker(cfg)
    assert isinstance(router, LanguageRouter)
    assert isinstance(router.checkers["en"], HarperChecker)


def test_harper_ls_diagnostics_in_helix(tmp_path):
    """harper-ls reports hints by default and tags spelling with the rule "SpellCheck"."""
    from test_helix import FailingChecker, assert_at, helix_screenshot

    code = ["# compute the averge of all values", "def average(values):",
            "    # it return the mean", "    return sum(values) / len(values)"]
    screen = helix_screenshot(code=code, first=1, cursor=1)
    store = DiagnosticsStore(tmp_path)
    doc = "\n".join(code)
    store.publish("harper-ls", {"uri": "file:///home/t/project/src/stats.py", "diagnostics": [
        {"range": {"start": {"line": 0, "character": 14}, "end": {"line": 0, "character": 20}},
         "severity": 4, "source": "Harper", "code": "SpellCheck",
         "message": "Did you mean “average”?"},
        {"range": {"start": {"line": 2, "character": 9}, "end": {"line": 2, "character": 15}},
         "severity": 4, "source": "Harper", "code": "AgreementCheck",
         "message": "Use “returns”."},
    ]}, document=doc)
    service = CheckerService(config=config.load(tmp_path / "none.toml"),
                             checker=FailingChecker(), store=store)

    issues = sorted(service.check_image(screen.image), key=lambda i: i.box.y)

    assert [(i.text, i.kind, i.animal) for i in issues] == [
        ("averge", "spelling", "otter"), ("return", "grammar", "sea_lion")]
    assert_at(issues[0].box, screen, 1, 14, 6)
    assert_at(issues[1].box, screen, 3, 9, 6)
