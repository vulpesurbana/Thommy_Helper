"""Textprüfung.

Ein Prüfer bekommt einen Text und liefert Treffer mit Zeichenposition.
Der Standard-Prüfer spricht mit einem lokalen LanguageTool-Server
(``languagetool-server`` bzw. ``java -cp languagetool-server.jar
org.languagetool.server.HTTPServer --port 8081``).
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class Treffer:
    start: int
    laenge: int
    nachricht: str
    art: str  # "rechtschreibung", "grammatik", "stil", "code", ...
    vorschlaege: list[str] = field(default_factory=list)


class Pruefer(Protocol):
    def pruefe(self, text: str) -> list[Treffer]: ...


# LanguageTool-Kategorien → unsere Fehlerarten
_LT_ARTEN = {
    "TYPOS": "rechtschreibung",
    "CASING": "rechtschreibung",
    "COMPOUNDING": "rechtschreibung",
    "GRAMMAR": "grammatik",
    "PUNCTUATION": "grammatik",
    "TYPOGRAPHY": "stil",
    "STYLE": "stil",
    "REDUNDANCY": "stil",
}


class LanguageToolPruefer:
    def __init__(self, url: str = "http://localhost:8081", sprache: str = "auto",
                 muttersprache: str = "de-DE", timeout: float = 10.0):
        self.url = url.rstrip("/") + "/v2/check"
        self.sprache = sprache
        self.muttersprache = muttersprache
        self.timeout = timeout

    def pruefe(self, text: str) -> list[Treffer]:
        if not text.strip():
            return []
        daten = urllib.parse.urlencode({
            "text": text,
            "language": self.sprache,
            "motherTongue": self.muttersprache,
            "preferredVariants": "de-DE,en-US",
        }).encode()
        with urllib.request.urlopen(self.url, data=daten, timeout=self.timeout) as antwort:
            ergebnis = json.load(antwort)
        return [self._umwandeln(m) for m in ergebnis.get("matches", [])]

    @staticmethod
    def _umwandeln(m: dict) -> Treffer:
        kategorie = m.get("rule", {}).get("category", {}).get("id", "")
        return Treffer(
            start=m["offset"],
            laenge=m["length"],
            nachricht=m.get("message", ""),
            art=_LT_ARTEN.get(kategorie, "grammatik"),
            vorschlaege=[r["value"] for r in m.get("replacements", [])[:3]],
        )
