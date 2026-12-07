"""Der Prüf-Dienst: Bild rein, Fehler mit Bildschirmposition und Tier raus.

Aufruf zum Testen:

    python -m thommy.pruefdienst screenshot.png
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass

from PIL import Image

from . import ocr
from .pruefer import LanguageToolPruefer, Pruefer

# Vorläufige Zuordnung Fehlerart → Tier (noch nicht endgültig entschieden)
TIERE = {
    "rechtschreibung": "otter",
    "grammatik": "seeloewe",
    "stil": "seeloewe",
    "code": "waschbaer",
}


@dataclass
class Fehler:
    box: ocr.Box
    text: str
    nachricht: str
    art: str
    tier: str
    vorschlaege: list[str]


def pruefe_zeilen(zeilen: list[ocr.Zeile], pruefer: Pruefer) -> list[Fehler]:
    """Prüft die Zeilen als zusammenhängenden Text und ordnet Treffer den Wortboxen zu."""
    gesamt, starts = [], []
    pos = 0
    for zeile in zeilen:
        starts.append(pos)
        gesamt.append(zeile.text)
        pos += len(zeile.text) + 1  # Zeilenumbruch
    text = "\n".join(gesamt)

    fehler = []
    for t in pruefer.pruefe(text):
        # Zeile finden, in der der Treffer beginnt
        idx = max(i for i, s in enumerate(starts) if s <= t.start)
        zeile = zeilen[idx]
        lokal = t.start - starts[idx]
        woerter = zeile.woerter_im_bereich(lokal, lokal + t.laenge)
        if not woerter:
            continue
        fehler.append(Fehler(
            box=ocr.Box.vereinige([w.box for w in woerter]),
            text=text[t.start:t.start + t.laenge],
            nachricht=t.nachricht,
            art=t.art,
            tier=TIERE.get(t.art, "otter"),
            vorschlaege=t.vorschlaege,
        ))
    return fehler


def pruefe_bild(bild: Image.Image, pruefer: Pruefer | None = None,
                versatz: tuple[int, int] = (0, 0)) -> list[Fehler]:
    zeilen = ocr.erkenne(bild, versatz=versatz)
    return pruefe_zeilen(zeilen, pruefer or LanguageToolPruefer())


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Bild per OCR prüfen und Fehler als JSON ausgeben")
    p.add_argument("bild")
    p.add_argument("--languagetool", default="http://localhost:8081",
                   help="Adresse des LanguageTool-Servers")
    p.add_argument("--nur-ocr", action="store_true", help="Nur erkannten Text ausgeben")
    args = p.parse_args(argv)

    bild = Image.open(args.bild)
    if args.nur_ocr:
        for z in ocr.erkenne(bild):
            print(z.box, z.text)
        return 0
    fehler = pruefe_bild(bild, LanguageToolPruefer(args.languagetool))
    json.dump([asdict(f) for f in fehler], sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
