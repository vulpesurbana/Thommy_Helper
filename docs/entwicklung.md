# Entwicklung

## Projektstruktur

```
thommy_helper/
├── assets/tiere/        Comic-Tiere (SVG)
├── docs/                Dokumentation
│   └── bilder/          Animationen für die Doku
├── scripts/
│   └── doku_animation.py  erzeugt die Doku-Animationen
├── thommy/
│   ├── ocr.py           Texterkennung mit Wortpositionen
│   ├── pruefer.py       Prüfer-Schnittstelle + LanguageTool
│   └── pruefdienst.py   Prüf-Dienst und Kommandozeile
├── tests/               Tests (pytest)
├── CLAUDE.md            Hinweise für Claude
└── requirements.txt
```

## Tests

```bash
pip install pytest
python -m pytest
```

Die Tests brauchen Tesseract mit deutschen Sprachdaten und die Schrift
DejaVu Sans (`fonts-dejavu-core`), aber keinen LanguageTool-Server: Dafür gibt es
einen Ersatz-Prüfer in den Tests.

## Dokumentation pflegen

Jede Änderung am Code wird in der README und den passenden Dateien unter
`docs/` mitgepflegt und mit hochgeladen.

## Fahrplan

1. ~~Comic-Tiere als SVG~~
2. ~~Prüf-Dienst: OCR mit Wortpositionen + LanguageTool~~
3. Overlay, in dem ein Tier per Tastenkürzel erscheint
4. Screenshot des aktiven Fensters → Tiere an echten Fehlerstellen
5. LSP-Proxy für Code-Fehler aus Helix
6. Animation: Tier streicht das falsche Wort durch, Sprechblase mit Korrektur
7. Feinschliff: Dauer-Modus, Einstellungen
