# Installation

Thommy Helper ist für **Ubuntu Linux** gedacht.

## 1. Texterkennung (Tesseract)

```bash
sudo apt install tesseract-ocr tesseract-ocr-deu
```

`tesseract-ocr-deu` bringt die deutschen Sprachdaten mit, Englisch ist bereits enthalten.
Prüfen:

```bash
tesseract --list-langs   # sollte deu und eng enthalten
```

## 2. Python-Pakete

Python 3.11 oder neuer.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 3. LanguageTool (Rechtschreibung und Grammatik)

LanguageTool läuft als lokaler Server, die Texte verlassen den Rechner nicht.
Es braucht Java:

```bash
sudo apt install default-jre
```

Dann LanguageTool von [languagetool.org](https://languagetool.org/download/) herunterladen,
entpacken und den Server starten:

```bash
java -cp languagetool-server.jar org.languagetool.server.HTTPServer --port 8081
```

Thommy Helper erwartet den Server standardmäßig unter `http://localhost:8081`.
Eine andere Adresse lässt sich mit `--languagetool` angeben.

## 4. Testen

```bash
python -m thommy.pruefdienst screenshot.png --nur-ocr
python -m thommy.pruefdienst screenshot.png
```

## Hinweis zu Wayland

Ubuntu nutzt standardmäßig GNOME unter Wayland. Dort dürfen Programme weder
frei platzierte Overlays zeichnen noch ohne Rückfrage Screenshots machen.
Wie das Overlay unter Wayland umgesetzt wird, ist noch offen
(siehe [Architektur](architektur.md#offene-fragen)).
