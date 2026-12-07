# Checker service

The checker service takes an image (e.g. a screenshot), recognizes the text in it
and returns every error it finds together with its position on screen.

## How it works

1. **Prepare the image** (`ocr._prepare`): grayscale; dark backgrounds
   (terminal, dark mode) are inverted; the image is scaled up 2×, because
   Tesseract recognizes small screen text much better that way.
2. **Text recognition** (`ocr.recognize`): Tesseract with `deu+eng`. Words with
   low recognition confidence (below 30 %) are dropped. The result is a list of
   lines, each word with its box and character position within the line.
3. **Check** (`service.check_lines`): all lines are joined into one text
   and passed to the checker.
4. **Map back:** each match is assigned to the affected words via its character
   position; their boxes give the error position.
5. **Pick an animal** based on the error type (see [Animals](animals.md)).

## Command line

```bash
python -m thommy.service IMAGE [--ocr-only] [--languagetool URL]
```

| Option | Meaning |
|---|---|
| `--ocr-only` | Only print the recognized text with positions |
| `--languagetool URL` | Address of the LanguageTool server (default `http://localhost:8081`) |

## Output format

A JSON list with one entry per error:

```json
[
  {
    "box": {"x": 312, "y": 248, "w": 38, "h": 13},
    "text": "rivr",
    "message": "Possible spelling mistake found.",
    "kind": "spelling",
    "animal": "otter",
    "suggestions": ["river"]
  }
]
```

| Field | Meaning |
|---|---|
| `box` | Position in screen coordinates (pixels) |
| `text` | The faulty text |
| `message` | Explanation from the checker |
| `kind` | Error kind: `spelling`, `grammar`, `style`, `code` |
| `animal` | Animal: `otter`, `sea_lion`, `raccoon` |
| `suggestions` | Up to three suggested corrections |

If only part of the screen (e.g. one window) was captured, pass its position
as `offset` to `check_image`.

## As a library

```python
from PIL import Image
from thommy.service import check_image

issues = check_image(Image.open("screenshot.png"), offset=(0, 0))
```

## Custom checkers

A checker is any object with a method `check(text) -> list[Match]`
(see `thommy/checkers.py`). This is how the code checker (LSP proxy) or other
checks will plug in later.

## Error types

| LanguageTool category | Error type |
|---|---|
| TYPOS, CASING, COMPOUNDING | `spelling` |
| GRAMMAR, PUNCTUATION | `grammar` |
| TYPOGRAPHY, STYLE, REDUNDANCY | `style` |
| anything else | `grammar` |
