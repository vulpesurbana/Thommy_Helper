# Thommy Helper 🦝🦭🦦

Ein Desktop-Overlay für Linux, das beim Prüfen von Code und Text hilft:
Wann immer ein Fehler gefunden wird, taucht direkt daneben ein kleiner
Comic-Waschbär, -Seelöwe oder -Otter auf und erklärt in einer Sprechblase,
was nicht stimmt.

## Idee

- **Programmübergreifend:** Das Overlay liegt über allen Fenstern und lässt Klicks durch.
- **Bildschirm-Texterkennung (OCR):** Der Inhalt des aktiven Fensters wird erkannt,
  inklusive der Position jedes Wortes auf dem Bildschirm.
- **Prüfung:**
  - Text: Rechtschreibung und Grammatik mit LanguageTool (lokal)
  - Code: Fehlermeldungen der Language Server, mit denen der Editor Helix arbeitet
- **Anzeige:** An jeder Fehlerstelle hüpft eines der Tiere ins Bild.

## Geplanter Aufbau

| Baustein | Technik |
|---|---|
| Zielsystem | Ubuntu Linux |
| Overlay | offen, hängt von Wayland/X11 und Desktop ab (siehe unten) |
| OCR | Tesseract (Deutsch + Englisch) |
| Textprüfung | LanguageTool (lokaler Server) |
| Codeprüfung | LSP-Proxy zwischen Helix und den Language Servern |
| Tiere | Comic-SVGs in `assets/tiere/` (Waschbär, Seelöwe, Otter), mit Hüpf-Animation |

### Code-Fehler aus Helix

Helix nutzt Language Server, die Fehler mit Zeile und Spalte melden.
Ein kleiner Proxy zwischen Helix und Language Server liest diese Meldungen
mit und gibt sie an das Overlay weiter, ohne dass Helix verändert werden muss.
Die OCR findet dann, **wo** die betroffene Stelle auf dem Bildschirm steht.

### Offene Frage: Wayland

Ubuntu nutzt standardmäßig GNOME unter Wayland. Dort dürfen normale Programme
weder frei platzierte Overlays zeichnen noch ohne Rückfrage Screenshots machen.
Mögliche Lösung: eine GNOME-Shell-Erweiterung für Overlay und Screenshot,
die mit einem Python-Hintergrunddienst (OCR, Prüfung) kommuniziert.

## Prüf-Dienst ausprobieren

Voraussetzungen unter Ubuntu:

```
sudo apt install tesseract-ocr tesseract-ocr-deu
pip install -r requirements.txt
```

Für die Textprüfung muss ein LanguageTool-Server lokal laufen (Standard: Port 8081).

```
python -m thommy.pruefdienst screenshot.png --nur-ocr   # nur Texterkennung
python -m thommy.pruefdienst screenshot.png             # Fehler als JSON
```

Jeder Fehler enthält Bildschirmposition, Nachricht, Vorschläge und das Tier.
Vorläufige Zuordnung: Rechtschreibung → Otter, Grammatik/Stil → Seelöwe, Code → Waschbär.

## Fahrplan

1. Overlay, in dem ein Tier per Tastenkürzel an einer Testposition erscheint
2. Screenshot des aktiven Fensters + OCR mit Wortpositionen
3. Textprüfung mit LanguageTool, Tiere an echten Fehlerstellen
4. LSP-Proxy für Helix
5. Feinschliff: Animationen, Tier je Fehlerart, Dauer-Modus
