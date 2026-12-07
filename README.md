# Thommy Helper

<p>
  <img src="assets/animals/raccoon.svg" width="64" alt="Raccoon">
  <img src="assets/animals/sea_lion.svg" width="64" alt="Sea lion">
  <img src="assets/animals/otter.svg" width="64" alt="Otter">
</p>

A desktop overlay for NixOS (GNOME) that helps you check code and text.
Whenever Thommy Helper finds a mistake, a little comic raccoon, sea lion or
otter pops up right next to it and explains in a speech bubble what's wrong.

> **Status:** early development. The checker service (text recognition, Harper,
> LanguageTool, Helix integration) works; the overlay has not been built yet.

## What it looks like

**Otter – spelling**

<img src="docs/images/animation_otter.gif" width="560" alt="Otter strikes through a typo">

**Sea lion – grammar and style**

<img src="docs/images/animation_sea_lion.gif" width="560" alt="Sea lion strikes through a grammar mistake">

**Raccoon – code**

<img src="docs/images/animation_raccoon.gif" width="560" alt="Raccoon strikes through a code error in Helix">

*(Preview of the planned animation.)*

## Features

- **Works in any application:** Thommy Helper reads the screen using text
  recognition (OCR), so it needs no integration with individual programs.
- **Spelling and grammar**, all local: English via [Harper](https://github.com/Automattic/harper)
  (fast, no server), German via LanguageTool. The language is detected per line.
- **Code errors in [Helix](docs/helix-integration.md):** diagnostics from the
  language servers Helix already uses, placed exactly on the faulty code.
  Works with Helix's default setup; other editors can be added as profiles.
- **Comic animals at the error:** the animal hops next to the wrong word,
  strikes it through and shows the correction in a speech bubble.
  Each animal stands for one type of error:

| Animal | Error type |
|---|---|
| Otter | Spelling |
| Sea lion | Grammar and style |
| Raccoon | Code |

## Quick start

```bash
# try it (Nix flake; includes Tesseract with German and English)
nix run github:vulpesurbana/Thommy_Helper -- screenshot.png --ocr-only

# text recognition + checking (requires a running LanguageTool server,
# on NixOS: services.languagetool.enable = true;)
nix run github:vulpesurbana/Thommy_Helper -- screenshot.png
```

See the [installation guide](docs/installation.md) for installing it on NixOS, setting up LanguageTool
and the [Helix integration](docs/helix-integration.md) for code errors.

## Documentation

| Document | Contents |
|---|---|
| [Installation](docs/installation.md) | Setup on NixOS (flake), LanguageTool, other distributions |
| [Architecture](docs/architecture.md) | How the building blocks fit together |
| [Checker service](docs/checker-service.md) | Text recognition, checking, output format |
| [Helix integration](docs/helix-integration.md) | Code errors from Helix's language servers |
| [Configuration](docs/configuration.md) | All settings and their defaults |
| [Animals](docs/animals.md) | The comic animals, their roles and the animation |
| [Development](docs/development.md) | Project structure, tests, roadmap |

## Roadmap

- [x] Comic animals as SVG
- [x] Checker service: text recognition with word positions + LanguageTool
- [x] LSP proxy + Helix profile for code errors (incl. relative numbers, soft wrap, tabs)
- [x] Harper for English text and comments, language detection
- [ ] Overlay as a GNOME Shell extension: an animal appears on a keyboard shortcut
- [ ] Screenshot of the active window → animals at real error positions
- [ ] Animation: animal strikes through the wrong word, speech bubble with correction
- [ ] Polish: continuous mode, settings
