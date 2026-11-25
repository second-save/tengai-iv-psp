# Status

## Current phase
Phases 3 (identity build) and 4 (extract) done. Phase 5 engine spike under way: the event-text renderer is mapped,
the VWF is designed but not written. Phase 2 (debug tool) not started.

## Done
- 2026-11-25 (session 1): repo setup, recon, archive/TOC and text formats, rulings D1-D6.
- 2026-11-25 (session 2):
  - `tools/build.py` -> `build/tengai4_en.iso`: rom check, `script/*.csv` into the 14 area archives, TOCs
    re-pointed, text-window buffer bumps (`BOOT_PATCHES`), plain-ELF EBOOT.BIN, and the BOOT.BIN **file table**
    (LBA, size) re-pointed for files that moved. With nothing translated the ISO is byte-identical (checked by cmp).
  - `tools/script.py extract` -> `script/area_01..14.csv` (id, jp, en; 11,979 lines; `{w}` / `\n` / `{xHH}`),
    roundtrip and identity tests in `tests/test_formats.py` (6 tests).
  - `build.py --markers[=N]`: marker build. Short markers and 70-char markers on every line both boot to the first
    dialogue (`work/qa/mk70`). The old "80-char crash" was the file table, not a line limit.
  - Engine spike notes in `docs/re/README.md` §Engine: text reader, typing loop, glyph blit (4bpp, 4 px steps,
    overwrite), measure function, buffer-size constants, event box clip at 352 px.
  - Tools: `tools/memwatch.py` (break on RAM reads/writes from a PPSSPP state, log PCs), `tools/marker_exp.py`
    (separate marker widths for S and E lines), `.venv` with capstone for `disasm.py`, `tools/iso9660.py` copied,
    `tools/build_sign_np.sh` copied from the collection repo (not run yet).

## Next
1. VWF (D5), event text: rewrite the blit at code 0x49700 as a pixel-x OR blitter; ASCII advance from a width table
   in the typing loop (0x4ba18) and the measure function (0x49ec0); get the ASCII glyph format from 0x4bed0 and draw
   or measure widths for the table (record the font in `docs/fonts.md`). PRX: no new `jal`/`lui` without reloc slots.
2. Find which renderer shows section 0 strings (field/NPC talk?) and the menu/battle text, and whether they share
   0x49700 / 0x4bed0. In the park scene no `[S..]` marker showed yet; talk to an NPC in New Orleans.
3. Debug tool (phase 2): warp to scenes. `area_XX_dbg.prx` and `*_dbg.prx` modules on the disc may be leftover debug
   builds: look at them first.
4. System text in BOOT.BIN (~1050 strings), onmem.bin, minigame modules; graphics survey.
5. Glossary from the script, then translate in batches (only after the width gate).
6. Release needs a signed EBOOT: run `tools/build_sign_np.sh`, add signing to build.py.

## Open questions for the user
- Credits (staff roll in BOOT.BIN): keep Japanese or translate? (default: leave)
