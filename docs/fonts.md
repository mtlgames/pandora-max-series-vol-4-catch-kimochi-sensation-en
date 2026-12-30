# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/english.py` ART | Original scanlines drawn for this project | MIT, same as repository | yes | 95 printable ASCII characters | Scaled vertically, outlined and encoded as 2bpp sprites |

The build also reads existing glyphs from the player's verified disc. It preserves the name keyboard's fixed-pitch letters. No original bitmap sheet is tracked.
