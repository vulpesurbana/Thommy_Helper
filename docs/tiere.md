# Die Tiere

| | Tier | Datei | Fehlerart |
|---|---|---|---|
| <img src="../assets/tiere/otter.svg" width="48"> | Otter | `assets/tiere/otter.svg` | Rechtschreibung |
| <img src="../assets/tiere/seeloewe.svg" width="48"> | Seelöwe | `assets/tiere/seeloewe.svg` | Grammatik und Stil |
| <img src="../assets/tiere/waschbaer.svg" width="48"> | Waschbär | `assets/tiere/waschbaer.svg` | Code |

Die Zuordnung ist vorläufig und steht an einer Stelle im Code:
`TIERE` in `thommy/pruefdienst.py`.

## Format

- SVG mit eingebettetem PNG (transparenter Hintergrund), Anzeigegröße 256 × 256 px
- Originalauflösung ca. 770–810 × 730–760 px, also auch vergrößert scharf
- Comicstil mit dicken dunklen Umrissen, damit die Tiere auf hellen und
  dunklen Hintergründen gut zu sehen sind
- IT-Look: Waschbär mit Laptop und `</>`-Hoodie, Seelöwe mit Cloud-Halsband,
  Otter mit Schraubenschlüssel und Terminal-Weste

## Animation: Wort durchstreichen (geplant)

So soll es aussehen:

![Otter streicht einen Tippfehler durch](bilder/animation_otter.gif)

![Seelöwe streicht einen Grammatikfehler durch](bilder/animation_seeloewe.gif)

![Waschbär streicht einen Code-Fehler in Helix durch](bilder/animation_waschbaer.gif)

*(Vorschau; erzeugt mit `python scripts/doku_animation.py`)*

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
