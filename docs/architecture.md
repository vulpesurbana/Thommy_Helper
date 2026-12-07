# Architecture

## Overview

```
  Screen / active window
              │ screenshot
              ▼
  ┌───────────────────────┐
  │ OCR (Tesseract)       │  text + position of every word
  └───────────┬───────────┘
              ▼
  ┌───────────────────────┐
  │ Editor profiles       │  is this Helix? → place LSP diagnostics
  └───────────┬───────────┘         ▲
              │ no editor          │ diagnostics store
              ▼                     │
  ┌───────────────────────┐   ┌─────┴────────────────┐
  │ Language router       │   │ LSP proxy            │◄── Helix ↔ language server
  │ en → Harper           │   └──────────────────────┘     (incl. harper-ls)
  │ de → LanguageTool     │
  └───────────┬───────────┘
              ▼
  Errors with screen position + animal
              │
              ▼
  ┌───────────────────────┐
  │ Overlay               │  animal strikes through the error  (planned)
  └───────────────────────┘
```

## Building blocks

| Building block | File | Status |
|---|---|---|
| Text recognition | `thommy/ocr.py` | done |
| Text checking | `thommy/checkers.py` | done (Harper, LanguageTool, router) |
| Language detection | `thommy/language.py` | done (German/English) |
| Checker service | `thommy/service.py` | done |
| Configuration | `thommy/config.py` | done |
| LSP proxy | `thommy/lsp_proxy.py` | done |
| Diagnostics store | `thommy/diagnostics.py` | done |
| Visible columns | `thommy/textcols.py` | done |
| Editor profiles | `thommy/editors/` | done (Helix) |
| Animals | `assets/animals/` | done |
| Overlay (GNOME Shell extension) | – | open |

## Decisions

- **Overlay instead of a plugin:** Thommy Helper should work across all applications.
- **OCR instead of accessibility APIs:** works in every application, including
  the terminal. Terminal text (fixed width, high contrast) is recognized
  particularly reliably by Tesseract.
- **Local checking:** nothing goes to the internet.
- **Reuse Harper:** [Harper](https://github.com/Automattic/harper) (Apache-2.0) checks
  English in milliseconds without a server, and `harper-ls` covers comments in code.
  It only supports English, so German text still goes to LanguageTool; a small
  language detection routes each line.
- **Code errors via an LSP proxy:** Helix receives diagnostics from language servers.
  A proxy between Helix and the language server reads these messages along the way,
  without changing Helix. The language server says **what** is wrong, and OCR finds
  **where** it is on screen. Details: [Helix integration](helix-integration.md).
- **Default first, extensible:** everything works with Helix's default setup;
  deviations are set in the [configuration](configuration.md), and further editors
  can be added as profiles in `thommy/editors/`.
- **Local threshold for OCR:** screen text is binarized against its local
  surroundings, so dim text (line numbers) and text on colored bars (status line)
  are recognized as well.

- **Target platform: NixOS with GNOME.** GNOME is Wayland-only since version 50;
  there is no X11 session any more. Under Wayland, regular applications can neither
  draw a freely positioned overlay nor take screenshots without asking.
- **Packaging as a Nix flake:** `flake.nix` provides the package (Tesseract with
  German and English data included) and a development shell. LanguageTool runs via
  NixOS's `services.languagetool` module.
- **Overlay as a GNOME Shell extension:** the extension runs inside GNOME Shell, so it
  may draw on top of all windows and take screenshots. It handles the overlay,
  animations and the keyboard shortcut, and talks to the Python checker service
  (OCR + checking).
- **Animal mapping:** otter = spelling, sea lion = grammar and style, raccoon = code.

## Open questions

- How the extension and the Python service communicate (e.g. D-Bus or a local socket)
- Other desktops (KDE Plasma etc.) are not a target for now
