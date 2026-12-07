# Thommy Helper

<p>
  <img src="assets/tiere/waschbaer.svg" width="64" alt="Waschbär">
  <img src="assets/tiere/seeloewe.svg" width="64" alt="Seelöwe">
  <img src="assets/tiere/otter.svg" width="64" alt="Otter">
</p>

Ein Desktop-Overlay für Ubuntu Linux, das beim Prüfen von Code und Text hilft.
Wenn Thommy Helper einen Fehler findet, taucht direkt daneben ein kleiner
Comic-Waschbär, -Seelöwe oder -Otter auf und erklärt in einer Sprechblase,
was nicht stimmt.

> **Status:** frühe Entwicklung. Der Prüf-Dienst (Texterkennung + Prüfung) läuft,
> das Overlay ist noch nicht gebaut.

## So sieht es aus

**Otter – Rechtschreibung**

<img src="docs/bilder/animation_otter.gif" width="560" alt="Otter streicht einen Tippfehler durch">

**Seelöwe – Grammatik und Stil**

<img src="docs/bilder/animation_seeloewe.gif" width="560" alt="Seelöwe streicht einen Grammatikfehler durch">

**Waschbär – Code**

<img src="docs/bilder/animation_waschbaer.gif" width="560" alt="Waschbär streicht einen Code-Fehler in Helix durch">

*(Vorschau der geplanten Animation)*

## Funktionen

- **Funktioniert in jedem Programm:** Thommy Helper liest den Bildschirm per
  Texterkennung (OCR) und braucht deshalb keine Anbindung an einzelne Programme.
- **Rechtschreibung und Grammatik** über LanguageTool, lokal auf dem eigenen Rechner
- **Code-Fehler** aus dem Editor Helix über dessen Language Server (geplant)
- **Comic-Tiere an der Fehlerstelle:** Das Tier hüpft neben das falsche Wort,
  streicht es durch und zeigt die Korrektur in einer Sprechblase.
  Jedes Tier steht für eine Fehlerart:

| Tier | Fehlerart |
|---|---|
| Otter | Rechtschreibung |
| Seelöwe | Grammatik und Stil |
| Waschbär | Code |

*(Diese Zuordnung ist vorläufig.)*

## Schnellstart

```bash
sudo apt install tesseract-ocr tesseract-ocr-deu
pip install -r requirements.txt

# nur Texterkennung
python -m thommy.pruefdienst screenshot.png --nur-ocr

# Texterkennung + Prüfung (LanguageTool-Server muss laufen)
python -m thommy.pruefdienst screenshot.png
```

Wie du LanguageTool einrichtest, steht in der [Installationsanleitung](docs/installation.md).

## Dokumentation

| Dokument | Inhalt |
|---|---|
| [Installation](docs/installation.md) | Voraussetzungen und Einrichtung unter Ubuntu |
| [Architektur](docs/architektur.md) | Wie die Bausteine zusammenarbeiten |
| [Prüf-Dienst](docs/pruefdienst.md) | Texterkennung, Prüfung, Ausgabeformat |
| [Tiere](docs/tiere.md) | Die Comic-Tiere und ihre Zuordnung |
| [Entwicklung](docs/entwicklung.md) | Projektstruktur, Tests, Fahrplan |

## Fahrplan

- [x] Comic-Tiere als SVG
- [x] Prüf-Dienst: Texterkennung mit Wortpositionen + LanguageTool
- [ ] Overlay, in dem ein Tier per Tastenkürzel erscheint
- [ ] Screenshot des aktiven Fensters → Tiere an echten Fehlerstellen
- [ ] LSP-Proxy für Code-Fehler aus Helix
- [ ] Animation: Tier streicht das falsche Wort durch, Sprechblase mit Korrektur
- [ ] Feinschliff: Dauer-Modus, Einstellungen
