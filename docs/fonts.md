# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/english.py` ART | Original scanlines drawn for this project | MIT, same as repository | yes | 95 printable ASCII characters; small picture labels | Scaled vertically, outlined and encoded as 2bpp sprites |
| `fonts/LiberationSans-Bold.ttf`, `-Regular`, `LiberationSerif-Bold.ttf`, `-Regular` | github.com/liberationfonts/liberation-fonts 2.1.5 | OFL 1.1 (`Liberation-LICENSE.txt`) | yes | picture labels | none |
| `fonts/LiberationSansNarrow-Bold.ttf` | github.com/liberationfonts/liberation-sans-narrow 1.07.5 | GPL v2 with font exception (`LiberationSansNarrow-License.txt`) | yes, as drawn pixels | narrow picture labels | none |
| `fonts/Anton-Regular.ttf` | google/fonts ofl/anton | OFL 1.1 (`anton-OFL.txt`) | yes | heavy headline pictures | none |
| `fonts/Bangers-Regular.ttf` | google/fonts ofl/bangers | OFL 1.1 (`bangers-OFL.txt`) | yes | comic sound effects | none |
| `fonts/ComicNeue-Bold.ttf` | google/fonts ofl/comicneue | OFL 1.1 (`comicneue-OFL.txt`) | yes | hand-lettered pictures | none |
| `fonts/LilitaOne-Regular.ttf` | google/fonts ofl/lilitaone | OFL 1.1 (`lilitaone-OFL.txt`) | yes | round playful titles | none |
| `fonts/PatrickHand-Regular.ttf` | google/fonts ofl/patrickhand | OFL 1.1 (`patrickhand-OFL.txt`) | yes | handwriting | none |

The build also reads existing glyphs from the player's verified disc. It preserves the name keyboard's fixed-pitch letters. No original bitmap sheet is tracked.
