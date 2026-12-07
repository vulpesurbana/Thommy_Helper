# Checker service

The checker service takes an image (e.g. a screenshot), recognizes the text in it
and returns every error it finds together with its position on screen.

## How it works

1. **Prepare the image** (`ocr._prepare`): grayscale; dark backgrounds
   (terminal, dark mode) are inverted; contrast is stretched; the image is
   scaled up 2× and binarized with a local threshold (each pixel is compared
   with its surroundings), so dim text and text on colored bars are recognized too.
2. **Text recognition** (`ocr.recognize`): Tesseract with `deu+eng`. Words with
   low recognition confidence (below 30 %) are dropped. The result is a list of
   lines, each word with its box and character position within the line.
3. **Editor check:** if an editor profile recognizes its editor (e.g. Helix),
   the language server diagnostics for the shown file are placed on screen
   instead, and LanguageTool is skipped. See [Helix integration](helix-integration.md).
4. **Text check** (`CheckerService.check_lines`): otherwise all lines are joined
   into one text and passed to the text checker (see below).
5. **Map back:** each match is assigned to the affected words via its character
   position; their boxes give the error position.
6. **Pick an animal** based on the error type (see [Animals](animals.md)).

## Command line

```bash
thommy-check IMAGE [--ocr-only] [--languagetool URL]
```

| Option | Meaning |
|---|---|
| `--ocr-only` | Only print the recognized text with positions |
| `--languagetool URL` | Address of the LanguageTool server (default from the [configuration](configuration.md)) |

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
| `text` | The faulty text (empty for editor diagnostics) |
| `message` | Explanation from the checker |
| `kind` | Error kind: `spelling`, `grammar`, `style`, `code` |
| `animal` | Animal: `otter`, `sea_lion`, `raccoon` |
| `suggestions` | Up to three suggested corrections |

If only part of the screen (e.g. one window) was captured, pass its position
as `offset` to `check_image`.

## As a library

```python
from PIL import Image
from thommy.service import CheckerService

service = CheckerService()          # loads ~/.config/thommy-helper/config.toml
issues = service.check_image(Image.open("screenshot.png"), offset=(0, 0))
```

## Text checkers

| Checker | Languages | Notes |
|---|---|---|
| `HarperChecker` | English | Runs [`harper-cli`](https://github.com/Automattic/harper) locally; milliseconds per screen, no server, small memory footprint |
| `LanguageToolChecker` | German, English, … | Talks to a local LanguageTool server |
| `LanguageRouter` | – | Detects German or English per line (`thommy/language.py`) and sends each run of lines to the checker for that language |

By default English goes to Harper and German to LanguageTool (see `[text]` in
the [configuration](configuration.md)). If `harper-cli` is not installed,
LanguageTool handles English as well.

Harper is used through `harper-cli lint --format json`, which reports
character offsets, the lint kind, a message and suggestions. Harper's lint
kinds map to our error kinds: Spelling/Typo/Capitalization → `spelling`;
Style/Readability/Redundancy/… → `style`; everything else → `grammar`.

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
