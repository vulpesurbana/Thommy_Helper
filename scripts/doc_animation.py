"""Generates the animated GIFs for the docs (docs/images/).

Shows the planned sequence: the animal hops next to the wrong word,
strikes it through and shows the correction in a speech bubble.

    python scripts/doc_animation.py
"""

import base64
import io
import math
import random
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ANIMALS = ROOT / "assets" / "animals"
TARGET = ROOT / "docs" / "images"
import sys
sys.path.insert(0, str(ROOT / "tests"))
from fonts import font  # noqa: E402  (finds DejaVu on any distribution)

FPS = 25
W, H = 640, 210
RED = (224, 69, 58, 255)


def load_animal(name, height=84):
    svg = (ANIMALS / f"{name}.svg").read_text()
    png = base64.b64decode(re.search(r"base64,([^\"]+)", svg).group(1))
    image = Image.open(io.BytesIO(png)).convert("RGBA")
    image = image.crop(image.getbbox())
    return image.resize((round(image.width * height / image.height), height), Image.LANCZOS)


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def stroke_points(x1, x2, y, seed):
    rnd = random.Random(seed)
    points, x = [], x1
    while x < x2:
        points.append((x, y + math.sin(x / 9) * 1.2 + rnd.uniform(-0.6, 0.6)))
        x += 3
    points.append((x2, y))
    return points


def bubble(draw, x, y, text, font):
    tb = draw.textbbox((0, 0), text, font=font)
    w, h = tb[2] - tb[0] + 24, tb[3] - tb[1] + 18
    x = max(6, min(W - w - 6, x - w // 2))
    draw.rounded_rectangle([x, y - h, x + w, y], radius=12, fill=(250, 250, 248),
                           outline=(37, 48, 68), width=3)
    draw.text((x + 12, y - h + 7), text, font=font, fill=(37, 48, 68))


def scene(filename, animal, lines, error_line, error_word, correction, dark, mono, gutter=False):
    font = ImageFont.truetype(font("DejaVuSansMono.ttf" if mono else "DejaVuSans.ttf"), 22)
    bfont = ImageFont.truetype(font("DejaVuSans.ttf"), 16)
    bg = (40, 42, 54) if dark else (255, 255, 255)
    fg = (230, 230, 230) if dark else (30, 30, 30)
    animal_img = load_animal(animal)

    # text layout and position of the wrong word
    left, top, lh = (70 if gutter else 30), 120 - 30 * error_line, 30
    tmp = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    line = lines[error_line]
    i = line.index(error_word)
    wx1 = left + tmp.textlength(line[:i], font=font)
    wx2 = wx1 + tmp.textlength(error_word, font=font)
    wy = top + lh * error_line + 13  # vertical middle of the word
    points = stroke_points(wx1 - 3, wx2 + 3, wy, seed=len(filename))

    tw, th = animal_img.size
    line_end = left + tmp.textlength(line, font=font)
    start_x, land_x, end_x = -tw, wx1 - tw - 4, wx2 + 2
    rest_x = min(W - tw - 4, max(end_x, line_end + 12))
    ground = wy + 30

    phases = [0.3, 0.6, 0.9, 0.35, 1.6, 0.4, 0.6]  # idle, hop in, strike, hop aside, bubble, fade, idle
    marks = [sum(phases[:k]) for k in range(len(phases) + 1)]
    frames = []
    for f in range(round(marks[-1] * FPS)):
        t = f / FPS
        frame = Image.new("RGBA", (W, H), bg + (255,))
        d = ImageDraw.Draw(frame)
        if gutter:
            d.rectangle([0, 0, 52, H], fill=(33, 34, 44))
        for n, txt in enumerate(lines):
            y = top + lh * n
            if gutter:
                d.text((10, y), f"{n + 12:>3}", font=font, fill=(98, 114, 164))
            d.text((left, y), txt, font=font, fill=fg)

        x, y_off, sx, sy, alpha, stroke_to = None, 0, 1.0, 1.0, 1.0, wx1 - 3
        if marks[1] <= t < marks[2]:  # hop in
            p = (t - marks[1]) / phases[1]
            x = start_x + (land_x - start_x) * ease(p)
            y_off = -math.sin(p * math.pi) * 45
            if p > 0.85:
                sx, sy = 1.08, 0.9
        elif marks[2] <= t < marks[3]:  # strike through
            p = ease((t - marks[2]) / phases[2])
            x = land_x + (end_x - land_x) * p
            stroke_to = wx1 - 3 + (wx2 - wx1 + 6) * p
            y_off = -abs(math.sin(p * math.pi * 3)) * 5
        elif t >= marks[3]:
            stroke_to = wx2 + 3
            x = rest_x
            if t < marks[4]:  # hop to the end of the line
                p = (t - marks[3]) / phases[3]
                x = end_x + (rest_x - end_x) * ease(p)
                y_off = -math.sin(p * math.pi) * 28
            elif marks[5] <= t < marks[6]:
                alpha = 1 - (t - marks[5]) / phases[5]
            elif t >= marks[6]:
                x = None

        visible = [(px, py) for px, py in points if px <= stroke_to]
        if len(visible) > 1:
            d.line(visible, fill=RED, width=4, joint="curve")

        if x is not None:
            img = animal_img.resize((round(tw * sx), round(th * sy)), Image.LANCZOS)
            if alpha < 1:
                img.putalpha(img.getchannel("A").point(lambda v: int(v * alpha)))
            frame.alpha_composite(img, (round(x - (img.width - tw) / 2), round(ground - img.height + y_off)))
            if marks[4] <= t < marks[6]:
                bubble(ImageDraw.Draw(frame), int(x + tw / 2), int(ground - th - 8), correction, bfont)
        frames.append(frame)

    # shared palette from a frame with animal, stroke and bubble
    palette = frames[round((marks[4] + 0.2) * FPS)].convert("RGB").quantize(colors=255, method=Image.MEDIANCUT)
    pal_frames = [fr.convert("RGB").quantize(palette=palette, dither=Image.Dither.NONE) for fr in frames]
    TARGET.mkdir(parents=True, exist_ok=True)
    pal_frames[0].save(TARGET / filename, save_all=True, append_images=pal_frames[1:],
                       duration=1000 // FPS, loop=0, optimize=True, disposal=1)
    print(filename, (TARGET / filename).stat().st_size // 1024, "KB")


if __name__ == "__main__":
    scene("animation_otter.gif", "otter",
          ["Today is a beautiful day.", "The otter swims in the rivr."], 1,
          "rivr", "Did you mean “river”?", dark=False, mono=False)
    scene("animation_sea_lion.gif", "sea_lion",
          ["The children plays in the garden.", "Afterwards there is cake."], 0,
          "plays", "Better: “play”", dark=False, mono=False)
    scene("animation_raccoon.gif", "raccoon",
          ["def average(values):", "    return sum(values) / len(valus)"], 1,
          "valus", "Unknown name “valus”", dark=True, mono=True, gutter=True)
