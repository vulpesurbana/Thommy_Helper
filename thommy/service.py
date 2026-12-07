"""The checker service: image in, issues with screen position and animal out.

If an editor profile (e.g. Helix) recognizes its editor on screen, the issues
come from the language server diagnostics collected by the LSP proxy.
Otherwise the recognized text is checked with LanguageTool.

Try it:

    python -m thommy.service screenshot.png
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass

from PIL import Image

from . import config as config_module
from . import ocr
from .checkers import Checker, LanguageToolChecker
from .diagnostics import DiagnosticsStore
from .editors import EditorProfile, build_profiles


@dataclass
class Issue:
    box: ocr.Box
    text: str
    message: str
    kind: str
    animal: str
    suggestions: list[str]


class CheckerService:
    def __init__(self, config: dict | None = None, checker: Checker | None = None,
                 store: DiagnosticsStore | None = None,
                 profiles: list[EditorProfile] | None = None):
        self.config = config or config_module.load()
        self.checker = checker or LanguageToolChecker(self.config["languagetool"]["url"])
        self.store = store or DiagnosticsStore()
        self.profiles = profiles if profiles is not None else build_profiles(self.config)

    def animal_for(self, kind: str) -> str:
        return self.config["animals"].get(kind, "otter")

    def check_image(self, image: Image.Image, offset: tuple[int, int] = (0, 0)) -> list[Issue]:
        lines = ocr.recognize(image, offset=offset)
        for profile in self.profiles:
            view = profile.detect(lines, image, offset)
            if view is not None:
                issues = self.check_editor(profile, view)
                if view.skip_text_check:
                    return issues
                return issues + self.check_lines(lines)
        return self.check_lines(lines)

    def check_editor(self, profile: EditorProfile, view) -> list[Issue]:
        """Place the language server diagnostics for the file shown in the editor."""
        max_severity = self.config["diagnostics"]["max_severity"]
        sources = {k.lower(): v for k, v in self.config["sources"].items()}
        issues = []
        for d in self.store.for_file(view.file):
            if d.severity > max_severity:
                continue
            box = profile.locate(view, d)
            if box is None:
                continue
            kind = sources.get(d.source.lower(), sources.get(d.server.lower(), "code"))
            issues.append(Issue(box, "", d.message, kind, self.animal_for(kind), []))
        return issues

    def check_lines(self, lines: list[ocr.Line]) -> list[Issue]:
        """Check the lines as one text and map matches back to the word boxes."""
        texts, starts = [], []
        pos = 0
        for line in lines:
            starts.append(pos)
            texts.append(line.text)
            pos += len(line.text) + 1  # line break
        text = "\n".join(texts)

        issues = []
        for m in self.checker.check(text):
            # find the line in which the match starts
            idx = max(i for i, s in enumerate(starts) if s <= m.start)
            line = lines[idx]
            local = m.start - starts[idx]
            words = line.words_in_range(local, local + m.length)
            if not words:
                continue
            issues.append(Issue(
                box=ocr.Box.merge([w.box for w in words]),
                text=text[m.start:m.start + m.length],
                message=m.message,
                kind=m.kind,
                animal=self.animal_for(m.kind),
                suggestions=m.suggestions,
            ))
        return issues


def check_image(image: Image.Image, checker: Checker | None = None,
                offset: tuple[int, int] = (0, 0), **kwargs) -> list[Issue]:
    """Convenience wrapper around ``CheckerService``."""
    return CheckerService(checker=checker, **kwargs).check_image(image, offset)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Check an image via OCR and print issues as JSON")
    p.add_argument("image")
    p.add_argument("--languagetool", help="address of the LanguageTool server")
    p.add_argument("--ocr-only", action="store_true", help="only print the recognized text")
    args = p.parse_args(argv)

    image = Image.open(args.image)
    if args.ocr_only:
        for line in ocr.recognize(image):
            print(line.box, line.text)
        return 0
    config = config_module.load()
    if args.languagetool:
        config["languagetool"]["url"] = args.languagetool
    issues = CheckerService(config).check_image(image)
    json.dump([asdict(i) for i in issues], sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
