# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| fonts/LiberationSans-Bold.ttf, LiberationSans-BoldItalic.ttf | github.com/liberationfonts/liberation-fonts 2.1.5 | SIL OFL 1.1 (fonts/LICENSE-Liberation.txt) | yes | redrawn prop signs, minigame labels (`tools/gfxprops.py`) | none |
| fonts/Anton-Regular.ttf | github.com/google/fonts ofl/anton (2020) | SIL OFL 1.1 (fonts/LICENSE-Anton.txt) | yes | big minigame calls (sumo) | none |
| BOOT.BIN ASCII font (code 0x1271f8, 0xe0 glyphs 8x16 1bpp) | the game's own | game data (patched in place, not shipped as a file) | yes, as a patch | event dialogue and string-drawer ASCII (VWF, `tools/vwf.py`) | glyphs shifted to column 0; width table (ink + 1 px, space 4) written into blank slots 0x70..0x7d |
