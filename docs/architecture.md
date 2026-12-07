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
  ┌───────────────────────┐     ┌──────────────────────┐
  │ Checkers              │◄────│ LSP proxy (Helix)    │  planned
  │ LanguageTool, code    │     └──────────────────────┘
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
| Text checking | `thommy/pruefer.py` | done (LanguageTool) |
| Checker service | `thommy/pruefdienst.py` | done |
| Animals | `assets/tiere/` | done |
| Overlay | – | open |
| LSP proxy for Helix | – | open |

## Decisions

- **Overlay instead of a plugin:** Thommy Helper should work across all applications.
- **OCR instead of accessibility APIs:** works in every application, including
  the terminal. Terminal text (fixed width, high contrast) is recognized
  particularly reliably by Tesseract.
- **Local checking:** LanguageTool runs as a local server; nothing goes to the internet.
- **Code errors via an LSP proxy:** Helix receives diagnostics from language servers.
  A proxy between Helix and the language server reads these messages along the way,
  without changing Helix. The language server says **what** is wrong, and OCR finds
  **where** it is on screen.

## Open questions

- **Wayland or X11?** Under GNOME/Wayland, regular applications can't draw a freely
  positioned overlay. Possible solution: a GNOME Shell extension for the overlay and
  screenshots that talks to the Python checker service. Under X11, a regular
  PySide6 window would work.
- **Final mapping** of error types to animals
