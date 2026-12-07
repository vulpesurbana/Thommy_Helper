import re

import pytest
from PIL import Image, ImageDraw, ImageFont

from thommy import ocr
from thommy.pruefdienst import pruefe_bild
from thommy.pruefer import LanguageToolPruefer, Treffer

SCHRIFT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def bild_mit_text(zeilen, dunkel=False, groesse=16):
    hg, fg = ((30, 30, 36), (220, 220, 220)) if dunkel else ((255, 255, 255), (20, 20, 20))
    bild = Image.new("RGB", (640, 40 + 30 * len(zeilen)), hg)
    zeichnen = ImageDraw.Draw(bild)
    schrift = ImageFont.truetype(SCHRIFT, groesse)
    for i, z in enumerate(zeilen):
        zeichnen.text((20, 20 + 30 * i), z, fill=fg, font=schrift)
    return bild


class WortPruefer:
    """Test-Prüfer: meldet jedes Vorkommen bestimmter Wörter als Tippfehler."""

    def __init__(self, *woerter):
        self.woerter = woerter

    def pruefe(self, text):
        return [
            Treffer(m.start(), len(w), f"Tippfehler: {w}", "rechtschreibung", ["?"])
            for w in self.woerter
            for m in re.finditer(re.escape(w), text)
        ]


@pytest.mark.parametrize("dunkel", [False, True])
def test_ocr_erkennt_text_mit_positionen(dunkel):
    bild = bild_mit_text(["Das ist ein kleiner Test.", "Zweite Zeile hier."], dunkel=dunkel)
    zeilen = ocr.erkenne(bild)
    assert [z.text for z in zeilen] == ["Das ist ein kleiner Test.", "Zweite Zeile hier."]
    assert zeilen[0].box.y < zeilen[1].box.y
    assert 15 <= zeilen[0].woerter[0].box.x <= 25


def test_fehler_landet_an_der_richtigen_stelle():
    bild = bild_mit_text(["Heute ist ein schöner Tag.", "Der Otter schwimt im Fluss."])
    fehler = pruefe_bild(bild, WortPruefer("schwimt"), versatz=(100, 200))
    assert len(fehler) == 1
    f = fehler[0]
    assert f.text == "schwimt" and f.tier == "otter"
    # zweite Zeile, rechts vom Wort "Otter", in Bildschirmkoordinaten
    assert 200 + 45 <= f.box.y <= 200 + 60
    assert f.box.x > 100 + 100


def test_languagetool_antwort_wird_umgewandelt():
    m = {"offset": 4, "length": 7, "message": "Möglicher Tippfehler",
         "replacements": [{"value": "schwimmt"}, {"value": "a"}, {"value": "b"}, {"value": "c"}],
         "rule": {"category": {"id": "TYPOS"}}}
    t = LanguageToolPruefer._umwandeln(m)
    assert (t.start, t.laenge, t.art) == (4, 7, "rechtschreibung")
    assert t.vorschlaege == ["schwimmt", "a", "b"]
