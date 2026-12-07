# Installation

Thommy Helper targets **Ubuntu Linux**.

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
pip install -r requirements.txt
```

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
python -m thommy.pruefdienst screenshot.png --nur-ocr
python -m thommy.pruefdienst screenshot.png
```

## A note on Wayland

Ubuntu uses GNOME on Wayland by default. There, regular applications may
neither draw freely positioned overlays nor take screenshots without asking.
How the overlay will work under Wayland is still open
(see [Architecture](architecture.md#open-questions)).
