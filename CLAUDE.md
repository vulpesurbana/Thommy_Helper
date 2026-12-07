# Thommy Helper – Hinweise für Claude

Kommuniziere mit dem Nutzer auf Deutsch.

## Dokumentation immer mitpflegen

Bei jeder Änderung am Projekt README.md und die passenden Dateien unter `docs/`
aktualisieren (Funktionen, Status, Fahrplan, Architektur) und im selben Commit
mit auf GitHub hochladen. Dokumentation auf Deutsch.

## Getroffene Entscheidungen

- Desktop-Overlay über alle Programme hinweg (kein Editor-Plugin, keine Web-App)
- Zielsystem: Ubuntu Linux (nicht Windows)
- Texterfassung per OCR (Tesseract), nicht über Bedienungshilfen-Schnittstellen
- Editor des Nutzers: Helix → Code-Fehler über einen LSP-Proxy abgreifen
- Bei Fehlern erscheint ein Comic-Waschbär, -Seelöwe oder -Otter neben der Fehlerstelle

## Noch offen

- Wayland oder X11, welche Ubuntu-Version / welcher Desktop
- Davon abhängig: Overlay als GNOME-Shell-Erweiterung oder als eigenes Fenster (PySide6)
- Welches Tier bei welcher Fehlerart

Siehe README.md und docs/ für Konzept, Architektur und Fahrplan.
