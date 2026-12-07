# Thommy Helper – Hinweise für Claude

Kommuniziere mit dem Nutzer auf Deutsch.

## Dokumentation immer mitpflegen

Bei jeder Änderung am Projekt README.md und die passenden Dateien unter `docs/`
aktualisieren (Funktionen, Status, Fahrplan, Architektur) und im selben Commit
mit auf GitHub hochladen. Die Dokumentation ist auf **Englisch** (Repo soll
international bleiben); mit dem Nutzer weiterhin Deutsch sprechen.

## Getroffene Entscheidungen

- Desktop-Overlay über alle Programme hinweg (kein Editor-Plugin, keine Web-App)
- Zielsystem: Ubuntu Linux (nicht Windows)
- Texterfassung per OCR (Tesseract), nicht über Bedienungshilfen-Schnittstellen
- Editor des Nutzers: Helix → Code-Fehler über einen LSP-Proxy abgreifen
- Bei Fehlern erscheint ein Comic-Waschbär, -Seelöwe oder -Otter neben der Fehlerstelle
- Zielsystem ist Ubuntu 26.04 LTS → GNOME 50, nur Wayland (keine X11-Sitzung mehr)
- Overlay wird daher eine GNOME-Shell-Erweiterung (GJS, ES-Module), die mit dem
  Python-Prüf-Dienst kommuniziert
- Tier-Zuordnung: Otter = Rechtschreibung, Seelöwe = Grammatik/Stil, Waschbär = Code
- Helix: erst auf Standardeinstellungen abbilden, aber erweiterbar machen
  (Konfiguration in ~/.config/thommy-helper/config.toml, Editor-Profile in thommy/editors/).
  Code-Fehler kommen per LSP-Proxy (thommy-lsp-proxy), in Helix-Fenstern kein LanguageTool.

## Annahmen (noch vom Nutzer zu bestätigen)

- Desktop ist der Ubuntu-Standard GNOME (nicht KDE o. Ä.)

Code, Bezeichner und Kommentare sind auf Englisch.

Siehe README.md und docs/ (architecture.md, checker-service.md, animals.md,
development.md, installation.md) für Konzept, Architektur und Fahrplan.
