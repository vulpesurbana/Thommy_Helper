# Thommy Helper – Hinweise für Claude

Kommuniziere mit dem Nutzer auf Deutsch.

## Dokumentation immer mitpflegen

Bei jeder Änderung am Projekt README.md und die passenden Dateien unter `docs/`
aktualisieren (Funktionen, Status, Fahrplan, Architektur) und im selben Commit
mit auf GitHub hochladen. Die Dokumentation ist auf **Englisch** (Repo soll
international bleiben); mit dem Nutzer weiterhin Deutsch sprechen.

## Getroffene Entscheidungen

- Desktop-Overlay über alle Programme hinweg (kein Editor-Plugin, keine Web-App)
- Texterfassung per OCR (Tesseract), nicht über Bedienungshilfen-Schnittstellen
- Editor des Nutzers: Helix → Code-Fehler über einen LSP-Proxy abgreifen
- Bei Fehlern erscheint ein Comic-Waschbär, -Seelöwe oder -Otter neben der Fehlerstelle
- Zielsystem ist **NixOS** (vorher Ubuntu 26.04, vom Nutzer geändert). GNOME ist ab
  Version 50 nur Wayland. Paketierung als Nix-Flake (flake.nix: Paket + devShell),
  LanguageTool über services.languagetool. Nix-Builds sind hier nicht möglich
  (kein Binary-Cache), nur `nix eval` gegen einen nixpkgs-Klon.
- Overlay wird daher eine GNOME-Shell-Erweiterung (GJS, ES-Module), die mit dem
  Python-Prüf-Dienst kommuniziert
- Tier-Zuordnung: Otter = Rechtschreibung, Seelöwe = Grammatik/Stil, Waschbär = Code
- Helix: erst auf Standardeinstellungen abbilden, aber erweiterbar machen
  (Konfiguration in ~/.config/thommy-helper/config.toml, Editor-Profile in thommy/editors/).
  Code-Fehler kommen per LSP-Proxy (thommy-lsp-proxy), in Helix-Fenstern kein LanguageTool.
- Harper (github.com/Automattic/harper, nur Englisch) wird wiederverwendet: harper-cli für
  englischen Text, harper-ls für Kommentare in Helix. Deutsch weiter über LanguageTool,
  Sprache wird pro Zeile erkannt (thommy/language.py). Harper konnte hier nicht gebaut
  werden (Rust-Toolchain nicht erreichbar), getestet mit nachgebautem harper-cli.

## Annahmen (noch vom Nutzer zu bestätigen)

- Desktop unter NixOS ist GNOME (nicht KDE o. Ä.)

Code, Bezeichner und Kommentare sind auf Englisch.

Siehe README.md und docs/ (architecture.md, checker-service.md, animals.md,
development.md, installation.md) für Konzept, Architektur und Fahrplan.
