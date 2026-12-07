"""Text checkers.

A checker receives a text and returns matches with character positions.
- ``LanguageToolChecker`` talks to a local LanguageTool server (German and English).
- ``HarperChecker`` runs Harper's ``harper-cli`` (English only, fast, no server).
- ``LanguageRouter`` sends German text to one and English text to the other.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class Match:
    start: int
    length: int
    message: str
    kind: str  # "spelling", "grammar", "style", "code"
    suggestions: list[str] = field(default_factory=list)


class Checker(Protocol):
    def check(self, text: str) -> list[Match]: ...


# LanguageTool categories → our error kinds
_LT_KINDS = {
    "TYPOS": "spelling",
    "CASING": "spelling",
    "COMPOUNDING": "spelling",
    "GRAMMAR": "grammar",
    "PUNCTUATION": "grammar",
    "TYPOGRAPHY": "style",
    "STYLE": "style",
    "REDUNDANCY": "style",
}


class LanguageToolChecker:
    def __init__(self, url: str = "http://localhost:8081", language: str = "auto",
                 mother_tongue: str = "de-DE", timeout: float = 10.0):
        self.url = url.rstrip("/") + "/v2/check"
        self.language = language
        self.mother_tongue = mother_tongue
        self.timeout = timeout

    def check(self, text: str) -> list[Match]:
        if not text.strip():
            return []
        payload = urllib.parse.urlencode({
            "text": text,
            "language": self.language,
            "motherTongue": self.mother_tongue,
            "preferredVariants": "de-DE,en-US",
        }).encode()
        with urllib.request.urlopen(self.url, data=payload, timeout=self.timeout) as response:
            result = json.load(response)
        return [self._convert(m) for m in result.get("matches", [])]

    @staticmethod
    def _convert(m: dict) -> Match:
        category = m.get("rule", {}).get("category", {}).get("id", "")
        return Match(
            start=m["offset"],
            length=m["length"],
            message=m.get("message", ""),
            kind=_LT_KINDS.get(category, "grammar"),
            suggestions=[r["value"] for r in m.get("replacements", [])[:3]],
        )


# Harper lint kinds → our error kinds
_HARPER_KINDS = {
    "spelling": "spelling", "typo": "spelling", "capitalization": "spelling",
    "boundaryerror": "spelling",
    "style": "style", "readability": "style", "redundancy": "style",
    "enhancement": "style", "formatting": "style", "repetition": "style",
    "regionalism": "style", "nonstandard": "style",
}


class HarperChecker:
    """English grammar and spelling via ``harper-cli`` (https://github.com/Automattic/harper).

    Harper runs locally, needs no server and checks in milliseconds, but only
    supports English. Uses ``harper-cli lint --format json`` with the text on stdin.
    """

    def __init__(self, command: str = "harper-cli", dialect: str = "us", timeout: float = 10.0):
        self.command = command
        self.dialect = dialect
        self.timeout = timeout

    def available(self) -> bool:
        return shutil.which(self.command) is not None

    def check(self, text: str) -> list[Match]:
        if not text.strip():
            return []
        result = subprocess.run(
            [self.command, "lint", "--format", "json", "--quiet", "--dialect", self.dialect],
            input=text, capture_output=True, text=True, timeout=self.timeout,
        )
        # harper-cli exits with an error status when it finds lints; the JSON is still on stdout
        out = result.stdout
        start = out.find("[")
        if start < 0:
            if result.returncode != 0 and result.stderr.strip():
                raise RuntimeError(f"harper-cli failed: {result.stderr.strip()[:200]}")
            return []
        matches = []
        for file_result in json.loads(out[start:]):
            for lint in file_result.get("lints", []):
                span = lint["span"]  # character offsets, like Python string indices
                matches.append(Match(
                    start=span["char_start"],
                    length=span["char_end"] - span["char_start"],
                    message=lint.get("message", ""),
                    kind=_HARPER_KINDS.get(lint.get("kind", "").lower(), "grammar"),
                    suggestions=list(lint.get("suggestions", []))[:3],
                ))
        return matches


class LanguageRouter:
    """Sends each part of a text to the checker for its language.

    The text is split into lines; each line's language is detected (German or
    English), neighbouring lines of the same language are checked together,
    and the match positions are shifted back into the whole text.
    """

    def __init__(self, checkers: dict[str, "Checker"], default: str = "de"):
        self.checkers = checkers
        self.default = default

    def check(self, text: str) -> list[Match]:
        from .language import detect_lines

        matches = []
        for language, start, chunk in detect_lines(text, self.default):
            checker = self.checkers.get(language) or self.checkers[self.default]
            for m in checker.check(chunk):
                m.start += start
                matches.append(m)
        return matches


def build_text_checker(config: dict) -> "Checker":
    """The text checker described by the ``[text]`` section of the configuration."""
    languagetool = LanguageToolChecker(config["languagetool"]["url"])
    harper_cfg = config["harper"]
    harper = HarperChecker(harper_cfg["command"], harper_cfg["dialect"])
    choices = {"languagetool": languagetool, "harper": harper}

    checkers = {}
    for language, key in (("en", "english"), ("de", "german")):
        name = config["text"][key]
        checker = choices[name]
        if name == "harper" and not harper.available():
            checker = languagetool  # harper-cli not installed: fall back
        checkers[language] = checker
    if checkers["en"] is checkers["de"]:
        return checkers["en"]
    return LanguageRouter(checkers)
