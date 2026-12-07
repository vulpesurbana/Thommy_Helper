# Die Tiere

Jedes Tier steht für eine Fehlerart. Die Zuordnung ist vorläufig und steht
an einer Stelle im Code: `TIERE` in `thommy/pruefdienst.py`.

## Otter – Rechtschreibung

<img src="../assets/tiere/otter.svg" width="96" alt="Otter">

Datei: `assets/tiere/otter.svg`. Der Otter kümmert sich um Tippfehler,
Groß- und Kleinschreibung und Zusammenschreibung.

![Otter streicht einen Tippfehler durch](bilder/animation_otter.gif)

## Seelöwe – Grammatik und Stil

<img src="../assets/tiere/seeloewe.svg" width="96" alt="Seelöwe">

Datei: `assets/tiere/seeloewe.svg`. Der Seelöwe meldet Grammatik- und
Zeichensetzungsfehler sowie Stilhinweise.

![Seelöwe streicht einen Grammatikfehler durch](bilder/animation_seeloewe.gif)

## Waschbär – Code

<img src="../assets/tiere/waschbaer.svg" width="96" alt="Waschbär">

Datei: `assets/tiere/waschbaer.svg`. Der Waschbär zeigt Fehler aus den
Language Servern, z. B. im Editor Helix.

![Waschbär streicht einen Code-Fehler in Helix durch](bilder/animation_waschbaer.gif)

*(Animationen sind eine Vorschau; erzeugt mit `python scripts/doku_animation.py`.)*

## Format

- SVG mit eingebettetem PNG (transparenter Hintergrund), Anzeigegröße 256 × 256 px
- Originalauflösung ca. 770–810 × 730–760 px, also auch vergrößert scharf
- Comicstil mit dicken dunklen Umrissen, damit die Tiere auf hellen und
  dunklen Hintergründen gut zu sehen sind
- IT-Look: Waschbär mit Laptop und `</>`-Hoodie, Seelöwe mit Cloud-Halsband,
  Otter mit Schraubenschlüssel und Terminal-Weste

## Animation: Wort durchstreichen (geplant)

Wenn ein Fehler gefunden wird, läuft diese Animation ab:

1. **Auftauchen:** Das Tier hüpft links neben dem falschen Wort ins Bild.
2. **Durchstreichen:** Das Tier rutscht über das Wort nach rechts. Hinter ihm
   entsteht ein roter, leicht handgezeichnet wirkender Strich durch das Wort.
3. **Platz machen:** Nach dem Durchstreichen hüpft das Tier ans Zeilenende,
   damit es keinen Text verdeckt.
4. **Erklären:** Eine Sprechblase mit Fehlererklärung und Korrekturvorschlag erscheint.
5. **Bleiben:** Der Strich bleibt sichtbar, bis der Text korrigiert ist
   (nächster Scan findet den Fehler nicht mehr). Das Tier verschwindet nach
   ein paar Sekunden wieder.

Der Strich ist rein optisch im Overlay; der Text im Programm selbst wird nicht verändert.

Da jedes Tier ein einzelnes Bild ist, bewegt sich immer das ganze Tier
(hüpfen, rutschen, neigen, stauchen). Für echte Greifbewegungen bräuchte es
weitere Posen oder den Arm als eigene Ebene.
