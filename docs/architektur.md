# Architektur

## Überblick

```
  Bildschirm / aktives Fenster
              │ Screenshot
              ▼
  ┌───────────────────────┐
  │ OCR (Tesseract)       │  Text + Position jedes Wortes
  └───────────┬───────────┘
              ▼
  ┌───────────────────────┐     ┌──────────────────────┐
  │ Prüfer                │◄────│ LSP-Proxy (Helix)    │  geplant
  │ LanguageTool, Code    │     └──────────────────────┘
  └───────────┬───────────┘
              ▼
  Fehler mit Bildschirmposition + Tier
              │
              ▼
  ┌───────────────────────┐
  │ Overlay               │  Tier hüpft neben die Fehlerstelle  (geplant)
  └───────────────────────┘
```

## Bausteine

| Baustein | Datei | Status |
|---|---|---|
| Texterkennung | `thommy/ocr.py` | fertig |
| Textprüfung | `thommy/pruefer.py` | fertig (LanguageTool) |
| Prüf-Dienst | `thommy/pruefdienst.py` | fertig |
| Tiere | `assets/tiere/` | fertig |
| Overlay | – | offen |
| LSP-Proxy für Helix | – | offen |

## Entscheidungen

- **Overlay statt Plugin:** Thommy Helper soll programmübergreifend funktionieren.
- **OCR statt Bedienungshilfen-Schnittstellen:** Funktioniert in jedem Programm,
  auch im Terminal. Terminal-Text (feste Zeichenbreite, hoher Kontrast) erkennt
  Tesseract besonders zuverlässig.
- **Lokale Prüfung:** LanguageTool läuft als lokaler Server, nichts geht ins Internet.
- **Code-Fehler über LSP-Proxy:** Helix bekommt Fehlermeldungen von Language Servern.
  Ein Proxy zwischen Helix und Language Server liest diese Meldungen mit, ohne dass
  Helix verändert werden muss. Der Language Server sagt, **was** falsch ist, und
  die OCR findet, **wo** es auf dem Bildschirm steht.

## Offene Fragen

- **Wayland oder X11?** Unter GNOME/Wayland ist ein frei platziertes Overlay für
  normale Programme nicht möglich. Mögliche Lösung: eine GNOME-Shell-Erweiterung
  für Overlay und Screenshot, die mit dem Python-Prüf-Dienst kommuniziert.
  Unter X11 ginge ein eigenes Fenster mit PySide6.
- **Endgültige Zuordnung** von Fehlerarten zu Tieren
