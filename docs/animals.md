# The animals

Each animal stands for one type of error. The mapping is provisional and lives
in one place in the code: `TIERE` in `thommy/pruefdienst.py`.

## Otter – spelling

<img src="../assets/tiere/otter.svg" width="96" alt="Otter">

File: `assets/tiere/otter.svg`. The otter takes care of typos,
capitalization and compound words.

![Otter strikes through a typo](images/animation_otter.gif)

## Sea lion – grammar and style

<img src="../assets/tiere/seeloewe.svg" width="96" alt="Sea lion">

File: `assets/tiere/seeloewe.svg`. The sea lion reports grammar and
punctuation mistakes as well as style hints.

![Sea lion strikes through a grammar mistake](images/animation_seeloewe.gif)

## Raccoon – code

<img src="../assets/tiere/waschbaer.svg" width="96" alt="Raccoon">

File: `assets/tiere/waschbaer.svg`. The raccoon shows errors from language
servers, e.g. in the Helix editor.

![Raccoon strikes through a code error in Helix](images/animation_waschbaer.gif)

*(The animations are previews, generated with `python scripts/doku_animation.py`.
The examples are German, since German and English are both supported.)*

## Format

- SVG with an embedded PNG (transparent background), display size 256 × 256 px
- Original resolution approx. 770–810 × 730–760 px, so they stay sharp when scaled up
- Comic style with thick dark outlines, so the animals stand out on both light
  and dark backgrounds
- IT look: raccoon with laptop and `</>` hoodie, sea lion with cloud collar,
  otter with wrench and terminal vest

## Animation: striking through the word (planned)

When an error is found, this sequence plays:

1. **Appear:** the animal hops into view to the left of the wrong word.
2. **Strike through:** the animal slides across the word to the right, leaving
   a red, slightly hand-drawn line through the word behind it.
3. **Make room:** after striking through, the animal hops to the end of the
   line so it doesn't cover any text.
4. **Explain:** a speech bubble with an explanation and a suggested correction appears.
5. **Stay:** the line stays visible until the text is fixed (the next scan no
   longer finds the error). The animal disappears again after a few seconds.

The line exists only in the overlay; the text in the application itself is not changed.

Since each animal is a single image, the whole animal always moves
(hop, slide, tilt, squash). Real grabbing motions would need additional poses
or the arm as a separate layer.
