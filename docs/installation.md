# Installation

Thommy Helper targets **Ubuntu 26.04 LTS** with the default GNOME desktop.

## 1. Text recognition (Tesseract)

```bash
sudo apt install tesseract-ocr tesseract-ocr-deu
```

`tesseract-ocr-deu` adds the German language data; English is included by default.
Check:

```bash
tesseract --list-langs   # should include deu and eng
```

## 2. Python packages

Python 3.11 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

This installs the commands `thommy-check` (checker service) and
`thommy-lsp-proxy` (for the [Helix integration](helix-integration.md)).

## 3. LanguageTool (spelling and grammar)

LanguageTool runs as a local server, so your text never leaves your machine.
It requires Java:

```bash
sudo apt install default-jre
```

Download LanguageTool from [languagetool.org](https://languagetool.org/download/),
unpack it and start the server:

```bash
java -cp languagetool-server.jar org.languagetool.server.HTTPServer --port 8081
```

Thommy Helper expects the server at `http://localhost:8081` by default.
Use `--languagetool` to point it at a different address.

## 4. Try it

```bash
thommy-check screenshot.png --ocr-only
thommy-check screenshot.png
```

## 5. Helix (optional)

See [Helix integration](helix-integration.md).

## A note on Wayland

Ubuntu 26.04 runs GNOME 50, which is Wayland-only. There, regular applications may
neither draw freely positioned overlays nor take screenshots without asking.
That's why the overlay will be a GNOME Shell extension (not built yet, see
[Architecture](architecture.md#decisions)).
