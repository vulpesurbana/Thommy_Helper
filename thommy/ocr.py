"""Bildschirm-Texterkennung mit Tesseract.

Liefert den erkannten Text zeilenweise, wobei jedes Wort seine Position
auf dem Bildschirm behält. So lassen sich Fehler, die im Text gefunden
werden, später wieder einer Stelle auf dem Bildschirm zuordnen.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pytesseract
from PIL import Image, ImageOps, ImageStat


@dataclass(frozen=True)
class Box:
    x: int
    y: int
    w: int
    h: int

    @staticmethod
    def vereinige(boxen: list["Box"]) -> "Box":
        x1 = min(b.x for b in boxen)
        y1 = min(b.y for b in boxen)
        x2 = max(b.x + b.w for b in boxen)
        y2 = max(b.y + b.h for b in boxen)
        return Box(x1, y1, x2 - x1, y2 - y1)


@dataclass
class Wort:
    text: str
    box: Box
    konfidenz: float
    start: int = 0  # Zeichenposition im Zeilentext
    ende: int = 0


@dataclass
class Zeile:
    woerter: list[Wort] = field(default_factory=list)

    @property
    def text(self) -> str:
        return " ".join(w.text for w in self.woerter)

    @property
    def box(self) -> Box:
        return Box.vereinige([w.box for w in self.woerter])

    def woerter_im_bereich(self, start: int, ende: int) -> list[Wort]:
        """Alle Wörter, die sich mit dem Zeichenbereich [start, ende) überschneiden."""
        return [w for w in self.woerter if w.start < max(ende, start + 1) and w.ende > start]


def _vorbereiten(bild: Image.Image, skalierung: float) -> Image.Image:
    """Graustufen, dunkle Themes invertieren und vergrößern.

    Bildschirmtext ist oft klein; Tesseract erkennt ihn deutlich besser,
    wenn er hochskaliert und dunkel auf hell ist.
    """
    grau = ImageOps.grayscale(bild)
    if ImageStat.Stat(grau).mean[0] < 110:  # dunkler Hintergrund, z. B. Terminal
        grau = ImageOps.invert(grau)
    if skalierung != 1:
        grau = grau.resize(
            (round(grau.width * skalierung), round(grau.height * skalierung)),
            Image.LANCZOS,
        )
    return grau


def erkenne(
    bild: Image.Image,
    sprachen: str = "deu+eng",
    skalierung: float = 2.0,
    min_konfidenz: float = 30.0,
    versatz: tuple[int, int] = (0, 0),
) -> list[Zeile]:
    """Erkennt Text im Bild und gibt Zeilen mit Wortpositionen zurück.

    ``versatz`` ist die Position des Bildausschnitts auf dem Bildschirm,
    damit die Boxen in Bildschirmkoordinaten zurückkommen.
    """
    vorbereitet = _vorbereiten(bild, skalierung)
    daten = pytesseract.image_to_data(
        vorbereitet,
        lang=sprachen,
        config="--psm 3",
        output_type=pytesseract.Output.DICT,
    )

    zeilen: dict[tuple[int, int, int], Zeile] = {}
    for i, text in enumerate(daten["text"]):
        text = text.strip()
        konf = float(daten["conf"][i])
        if not text or konf < min_konfidenz:
            continue
        box = Box(
            round(daten["left"][i] / skalierung) + versatz[0],
            round(daten["top"][i] / skalierung) + versatz[1],
            round(daten["width"][i] / skalierung),
            round(daten["height"][i] / skalierung),
        )
        schluessel = (daten["block_num"][i], daten["par_num"][i], daten["line_num"][i])
        zeilen.setdefault(schluessel, Zeile()).woerter.append(Wort(text, box, konf))

    ergebnis = []
    for zeile in zeilen.values():
        pos = 0
        for wort in zeile.woerter:
            wort.start = pos
            wort.ende = pos + len(wort.text)
            pos = wort.ende + 1
        ergebnis.append(zeile)
    ergebnis.sort(key=lambda z: (z.box.y, z.box.x))
    return ergebnis
