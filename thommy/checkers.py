"""Text checkers.

A checker receives a text and returns matches with character positions.
The default checker talks to a local LanguageTool server
(``java -cp languagetool-server.jar org.languagetool.server.HTTPServer --port 8081``).
"""

from __future__ import annotations

import json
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
