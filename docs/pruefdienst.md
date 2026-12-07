# Prüf-Dienst

Der Prüf-Dienst nimmt ein Bild (z. B. einen Screenshot), erkennt den Text darin
und liefert alle gefundenen Fehler mit ihrer Position auf dem Bildschirm.

## Ablauf

1. **Bild vorbereiten** (`ocr._vorbereiten`): Graustufen; dunkle Hintergründe
   (Terminal, Dark Mode) werden invertiert; das Bild wird 2× vergrößert,
   weil Tesseract kleinen Bildschirmtext so besser erkennt.
2. **Texterkennung** (`ocr.erkenne`): Tesseract mit `deu+eng`. Wörter mit
   geringer Erkennungssicherheit (unter 30 %) werden verworfen. Ergebnis sind
   Zeilen, jedes Wort mit Box und Zeichenposition in der Zeile.
3. **Prüfen** (`pruefdienst.pruefe_zeilen`): Alle Zeilen werden zu einem Text
   zusammengesetzt und an den Prüfer gegeben.
4. **Zurückordnen:** Jeder Treffer wird über seine Zeichenposition den
   betroffenen Wörtern zugeordnet; deren Boxen ergeben die Fehlerposition.
5. **Tier wählen** nach Fehlerart (siehe [Tiere](tiere.md)).

## Kommandozeile

```bash
python -m thommy.pruefdienst BILD [--nur-ocr] [--languagetool URL]
```

| Option | Bedeutung |
|---|---|
| `--nur-ocr` | Nur erkannten Text mit Positionen ausgeben |
| `--languagetool URL` | Adresse des LanguageTool-Servers (Standard `http://localhost:8081`) |

## Ausgabeformat

Eine JSON-Liste, ein Eintrag pro Fehler:

```json
[
  {
    "box": {"x": 312, "y": 248, "w": 61, "h": 13},
    "text": "schwimt",
    "nachricht": "Möglicher Tippfehler gefunden.",
    "art": "rechtschreibung",
    "tier": "otter",
    "vorschlaege": ["schwimmt"]
  }
]
```

`box` ist in Bildschirmkoordinaten (Pixel). Wurde nur ein Fensterausschnitt
aufgenommen, gibt man dessen Position als `versatz` an `pruefe_bild` mit.

## Als Bibliothek

```python
from PIL import Image
from thommy.pruefdienst import pruefe_bild

fehler = pruefe_bild(Image.open("screenshot.png"), versatz=(0, 0))
```

## Eigene Prüfer

Ein Prüfer ist jedes Objekt mit einer Methode `pruefe(text) -> list[Treffer]`
(siehe `thommy/pruefer.py`). So lassen sich später der Code-Prüfer (LSP-Proxy)
oder andere Prüfungen einhängen.

## Fehlerarten

| LanguageTool-Kategorie | Fehlerart |
|---|---|
| TYPOS, CASING, COMPOUNDING | `rechtschreibung` |
| GRAMMAR, PUNCTUATION | `grammatik` |
| TYPOGRAPHY, STYLE, REDUNDANCY | `stil` |
| alles andere | `grammatik` |
