# Development

## Project structure

```
thommy_helper/
├── assets/tiere/          comic animals (SVG)
├── docs/                  documentation
│   └── images/            animations for the docs
├── scripts/
│   └── doku_animation.py  generates the doc animations
├── thommy/
│   ├── ocr.py             text recognition with word positions
│   ├── pruefer.py         checker interface + LanguageTool
│   └── pruefdienst.py     checker service and command line
├── tests/                 tests (pytest)
├── CLAUDE.md              notes for Claude
└── requirements.txt
```

The code currently uses German identifiers (e.g. `pruefdienst` = checker service,
`tier` = animal, `nachricht` = message).

## Tests

```bash
pip install pytest
python -m pytest
```

The tests need Tesseract with German language data and the DejaVu Sans font
(`fonts-dejavu-core`), but no LanguageTool server: the tests use a stand-in checker.

## Doc animations

```bash
python scripts/doku_animation.py
```

Regenerates the GIFs in `docs/images/` from the animal SVGs.

## Keeping the docs up to date

Every code change is reflected in the README and the relevant files under
`docs/` and pushed in the same commit.

## Roadmap

1. ~~Comic animals as SVG~~
2. ~~Checker service: OCR with word positions + LanguageTool~~
3. Overlay in which an animal appears on a keyboard shortcut
4. Screenshot of the active window → animals at real error positions
5. LSP proxy for code errors from Helix
6. Animation: animal strikes through the wrong word, speech bubble with correction
7. Polish: continuous mode, settings
