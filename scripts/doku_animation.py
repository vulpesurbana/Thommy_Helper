"""Erzeugt die animierten GIFs für die Doku (docs/bilder/).

Zeigt den geplanten Ablauf: Tier hüpft neben das falsche Wort,
streicht es durch und zeigt die Korrektur in einer Sprechblase.

    python scripts/doku_animation.py
"""

import base64
import io
import math
import random
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WURZEL = Path(__file__).resolve().parent.parent
TIERE = WURZEL / "assets" / "tiere"
ZIEL = WURZEL / "docs" / "bilder"
FONTS = Path("/usr/share/fonts/truetype/dejavu")

FPS = 25
B, H = 640, 210
ROT = (224, 69, 58, 255)


def tier_laden(name, hoehe=84):
    svg = (TIERE / f"{name}.svg").read_text()
    png = base64.b64decode(re.search(r"base64,([^\"]+)", svg).group(1))
    bild = Image.open(io.BytesIO(png)).convert("RGBA")
    bild = bild.crop(bild.getbbox())
    return bild.resize((round(bild.width * hoehe / bild.height), hoehe), Image.LANCZOS)


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def strich_punkte(x1, x2, y, seed):
    rnd = random.Random(seed)
    punkte, x = [], x1
    while x < x2:
        punkte.append((x, y + math.sin(x / 9) * 1.2 + rnd.uniform(-0.6, 0.6)))
        x += 3
    punkte.append((x2, y))
    return punkte


def blase(zeichnen, x, y, text, font, dunkel):
    tb = zeichnen.textbbox((0, 0), text, font=font)
    w, h = tb[2] - tb[0] + 24, tb[3] - tb[1] + 18
    x = max(6, min(B - w - 6, x - w // 2))
    hg = (250, 250, 250) if not dunkel else (245, 245, 240)
    zeichnen.rounded_rectangle([x, y - h, x + w, y], radius=12, fill=hg, outline=(37, 48, 68), width=3)
    zeichnen.text((x + 12, y - h + 7), text, font=font, fill=(37, 48, 68))
    return x + w // 2


def szene(datei, tier, zeilen, fehler_zeile, fehler_wort, korrektur, dunkel, mono, gutter=False):
    font = ImageFont.truetype(str(FONTS / ("DejaVuSansMono.ttf" if mono else "DejaVuSans.ttf")), 22)
    bfont = ImageFont.truetype(str(FONTS / "DejaVuSans.ttf"), 16)
    hg = (40, 42, 54) if dunkel else (255, 255, 255)
    fg = (230, 230, 230) if dunkel else (30, 30, 30)
    tier_bild = tier_laden(tier)

    # Textlayout und Position des falschen Wortes bestimmen
    links, oben, zh = (70 if gutter else 30), 120 - 30 * fehler_zeile, 30
    tmp = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    zeile = zeilen[fehler_zeile]
    i = zeile.index(fehler_wort)
    wx1 = links + tmp.textlength(zeile[:i], font=font)
    wx2 = wx1 + tmp.textlength(fehler_wort, font=font)
    wy = oben + zh * fehler_zeile + 13  # Mitte des Wortes
    punkte = strich_punkte(wx1 - 3, wx2 + 3, wy, seed=len(datei))

    tw, th = tier_bild.size
    zeilen_ende = links + tmp.textlength(zeile, font=font)
    start_x, lande_x, end_x = -tw, wx1 - tw - 4, wx2 + 2
    ruhe_x = min(B - tw - 4, max(end_x, zeilen_ende + 12))
    boden = wy + 30

    zeiten = [0.3, 0.6, 0.9, 0.35, 1.6, 0.4, 0.6]  # ruhe, hüpfen, streichen, hopser, blase, weg, ruhe
    marken = [sum(zeiten[:k]) for k in range(len(zeiten) + 1)]
    frames = []
    for f in range(round(marken[-1] * FPS)):
        t = f / FPS
        bild = Image.new("RGBA", (B, H), hg + (255,))
        z = ImageDraw.Draw(bild)
        if gutter:
            z.rectangle([0, 0, 52, H], fill=(33, 34, 44))
        for n, txt in enumerate(zeilen):
            y = oben + zh * n
            if gutter:
                z.text((10, y), f"{n + 12:>3}", font=font, fill=(98, 114, 164))
            z.text((links, y), txt, font=font, fill=fg)

        x, y_off, sx, sy, alpha, strich_bis = None, 0, 1.0, 1.0, 1.0, wx1 - 3
        if marken[1] <= t < marken[2]:  # reinhüpfen
            p = (t - marken[1]) / zeiten[1]
            x = start_x + (lande_x - start_x) * ease(p)
            y_off = -math.sin(p * math.pi) * 45
            if p > 0.85:
                sx, sy = 1.08, 0.9
        elif marken[2] <= t < marken[3]:  # durchstreichen
            p = ease((t - marken[2]) / zeiten[2])
            x = lande_x + (end_x - lande_x) * p
            strich_bis = wx1 - 3 + (wx2 - wx1 + 6) * p
            y_off = -abs(math.sin(p * math.pi * 3)) * 5
        elif t >= marken[3]:
            strich_bis = wx2 + 3
            x = ruhe_x
            if t < marken[4]:  # Hopser ans Zeilenende
                p = (t - marken[3]) / zeiten[3]
                x = end_x + (ruhe_x - end_x) * ease(p)
                y_off = -math.sin(p * math.pi) * 28
            elif marken[5] <= t < marken[6]:
                alpha = 1 - (t - marken[5]) / zeiten[5]
            elif t >= marken[6]:
                x = None

        sichtbar = [(px, py) for px, py in punkte if px <= strich_bis]
        if len(sichtbar) > 1:
            z.line(sichtbar, fill=ROT, width=4, joint="curve")

        if x is not None:
            ti = tier_bild.resize((round(tw * sx), round(th * sy)), Image.LANCZOS)
            if alpha < 1:
                a = ti.getchannel("A").point(lambda v: int(v * alpha))
                ti.putalpha(a)
            bild.alpha_composite(ti, (round(x - (ti.width - tw) / 2), round(boden - ti.height + y_off)))
            if marken[4] <= t < marken[6]:
                blase(ImageDraw.Draw(bild), int(x + tw / 2), int(boden - th - 8), korrektur, bfont, dunkel)
        frames.append(bild)

    # gemeinsame Palette aus einem Bild mit Tier, Strich und Blase
    palette = frames[round((marken[4] + 0.2) * FPS)].convert("RGB").quantize(colors=255, method=Image.MEDIANCUT)
    pal_frames = [fr.convert("RGB").quantize(palette=palette, dither=Image.Dither.NONE) for fr in frames]
    ZIEL.mkdir(parents=True, exist_ok=True)
    pal_frames[0].save(ZIEL / datei, save_all=True, append_images=pal_frames[1:],
                       duration=1000 // FPS, loop=0, optimize=True, disposal=1)
    print(datei, (ZIEL / datei).stat().st_size // 1024, "KB")


if __name__ == "__main__":
    szene("animation_otter.gif", "otter",
          ["Heute ist ein schöner Tag.", "Der Otter schwimt im Fluss."], 1,
          "schwimt", "Meintest du „schwimmt“?", dunkel=False, mono=False)
    szene("animation_seeloewe.gif", "seeloewe",
          ["Die Kinder spielt im Garten.", "Danach gibt es Kuchen."], 0,
          "spielt", "Besser: „spielen“", dunkel=False, mono=False)
    szene("animation_waschbaer.gif", "waschbaer",
          ["def mittelwert(werte):", "    return sum(werte) / len(wrte)"], 1,
          "wrte", "Unbekannter Name „wrte“", dunkel=True, mono=True, gutter=True)
