# Development

## Project structure

```
thommy_helper/
├── assets/animals/        comic animals (SVG)
├── docs/                  documentation
│   └── images/            animations for the docs
├── scripts/
│   └── doc_animation.py   generates the doc animations
├── thommy/
│   ├── ocr.py             text recognition with word positions
│   ├── checkers.py        checker interface, LanguageTool, Harper, language router
│   ├── language.py        German/English detection
│   ├── service.py         checker service and command line (thommy-check)
│   ├── config.py          configuration with defaults
│   ├── lsp_proxy.py       LSP proxy (thommy-lsp-proxy)
│   ├── diagnostics.py     store for language server diagnostics
│   ├── textcols.py        LSP positions → visible terminal columns
│   └── editors/
│       ├── __init__.py    editor profile interface
│       └── helix.py       Helix profile
├── tests/                 tests (pytest)
├── CLAUDE.md              notes for Claude
├── flake.nix              Nix package + development shell
├── pyproject.toml
└── requirements.txt
```

## Tests

```bash
nix develop        # on NixOS: everything the tests need
python -m pytest
```

Without Nix: `pip install -e . pytest`, plus Tesseract with German data and the
DejaVu fonts. The tests find the fonts via `fc-list`; `THOMMY_FONT_DIR` overrides that.

The tests need Tesseract with German language data and the DejaVu fonts, but no
LanguageTool server, language server or Helix:
they use a stand-in checker, a fake language server and rendered Helix-like
screenshots at font sizes from 11 to 28 px, with absolute and relative line
numbers, soft wrap, tabs and single-digit line numbers; and a stand-in
`harper-cli` that produces Harper's JSON format.

## Adding an editor

Write a profile with `detect(lines, image, offset) -> EditorView | None` and
`locate(view, diagnostic) -> Box | None` in `thommy/editors/`, register it in
`build_profiles` and add its options to `DEFAULTS["editors"]` in `config.py`.

## Doc animations

```bash
python scripts/doc_animation.py
```

Regenerates the GIFs in `docs/images/` from the animal SVGs.

## Keeping the docs up to date

Every code change is reflected in the README and the relevant files under
`docs/` and pushed in the same commit.

## Roadmap

1. ~~Comic animals as SVG~~
2. ~~Checker service: OCR with word positions + LanguageTool~~
3. Overlay as a GNOME Shell extension: an animal appears on a keyboard shortcut
4. Screenshot of the active window → animals at real error positions
5. ~~LSP proxy + Helix profile for code errors~~
6. Animation: animal strikes through the wrong word, speech bubble with correction
7. Polish: continuous mode, settings
