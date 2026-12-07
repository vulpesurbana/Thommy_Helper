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
| Text checking | `thommy/checkers.py` | done (LanguageTool) |
| Checker service | `thommy/service.py` | done |
| Animals | `assets/animals/` | done |
| Overlay (GNOME Shell extension) | – | open |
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

- **Target platform: Ubuntu 26.04 LTS with GNOME 50.** GNOME 50 is Wayland-only;
  there is no X11 session any more. Under Wayland, regular applications can neither
  draw a freely positioned overlay nor take screenshots without asking.
- **Overlay as a GNOME Shell extension:** the extension runs inside GNOME Shell, so it
  may draw on top of all windows and take screenshots. It handles the overlay,
  animations and the keyboard shortcut, and talks to the Python checker service
  (OCR + checking).
- **Animal mapping:** otter = spelling, sea lion = grammar and style, raccoon = code.

## Open questions

- How the extension and the Python service communicate (e.g. D-Bus or a local socket)
- Other desktops (KDE Plasma etc.) are not a target for now
