# Checker service

The checker service takes an image (e.g. a screenshot), recognizes the text in it
and returns every error it finds together with its position on screen.

## How it works

1. **Prepare the image** (`ocr._vorbereiten`): grayscale; dark backgrounds
   (terminal, dark mode) are inverted; the image is scaled up 2×, because
   Tesseract recognizes small screen text much better that way.
2. **Text recognition** (`ocr.erkenne`): Tesseract with `deu+eng`. Words with
   low recognition confidence (below 30 %) are dropped. The result is a list of
   lines, each word with its box and character position within the line.
3. **Check** (`pruefdienst.pruefe_zeilen`): all lines are joined into one text
   and passed to the checker.
4. **Map back:** each match is assigned to the affected words via its character
   position; their boxes give the error position.
5. **Pick an animal** based on the error type (see [Animals](animals.md)).

## Command line

```bash
python -m thommy.pruefdienst IMAGE [--nur-ocr] [--languagetool URL]
```

| Option | Meaning |
|---|---|
| `--nur-ocr` | Only print the recognized text with positions |
| `--languagetool URL` | Address of the LanguageTool server (default `http://localhost:8081`) |

## Output format

A JSON list with one entry per error:

```json
[
  {
    "box": {"x": 312, "y": 248, "w": 61, "h": 13},
    "text": "schwimt",
    "nachricht": "Möglicher Tippfehler gefunden.",
    "art": "rechtschreibung",
    "tier": "otter",
    "vorschlaege": ["schwimmt"]
  }
]
```

| Field | Meaning |
|---|---|
| `box` | Position in screen coordinates (pixels) |
| `text` | The faulty text |
| `nachricht` | Explanation from the checker |
| `art` | Error type: `rechtschreibung` (spelling), `grammatik` (grammar), `stil` (style), `code` |
| `tier` | Animal: `otter`, `seeloewe` (sea lion), `waschbaer` (raccoon) |
| `vorschlaege` | Up to three suggested corrections |

If only part of the screen (e.g. one window) was captured, pass its position
as `versatz` (offset) to `pruefe_bild`.

## As a library

```python
from PIL import Image
from thommy.pruefdienst import pruefe_bild

errors = pruefe_bild(Image.open("screenshot.png"), versatz=(0, 0))
```

## Custom checkers

A checker is any object with a method `pruefe(text) -> list[Treffer]`
(see `thommy/pruefer.py`). This is how the code checker (LSP proxy) or other
checks will plug in later.

## Error types

| LanguageTool category | Error type |
|---|---|
| TYPOS, CASING, COMPOUNDING | `rechtschreibung` (spelling) |
| GRAMMAR, PUNCTUATION | `grammatik` (grammar) |
| TYPOGRAPHY, STYLE, REDUNDANCY | `stil` (style) |
| anything else | `grammatik` (grammar) |
