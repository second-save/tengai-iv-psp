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
    roundtrip and identity tests in `tests/test_formats.py` (5 tests).
  - `build.py --markers[=N]`: marker build. Short markers and 70-char markers on every line both boot to the first
    dialogue (`work/qa/mk70`). The old "80-char crash" was the file table, not a line limit.
  - Engine spike notes in `docs/re/README.md` §Engine: text reader, typing loop, glyph blit (4bpp, 4 px steps,
    overwrite), measure function, buffer-size constants, event box clip at 352 px.
  - Tools: `tools/memwatch.py` (break on RAM reads/writes from a PPSSPP state, log PCs), `tools/marker_exp.py`
    (separate marker widths for S and E lines), `.venv` with capstone for `disasm.py`, `tools/iso9660.py` copied,
    `tools/build_sign_np.sh` copied from the collection repo (not run yet).

- 2026-11-26 (session 3): **VWF done** for event text and the string drawer (`tools/vwf.py`, design in
  `docs/re/README.md` §Engine): pixel-x transparent blit, widths from the game's own ASCII font re-spaced, mixed
  ASCII/kanji checked in-game (`work/qa/vwf_en`, `vwf_en2`), JP unchanged. Event line = 352 px (~57 chars).
  New tools: `mips.py` (assembler), `relocs.py` (build refuses patches on relocated words), `peek.py` (RAM dump
  from a state), `memwatch.py --exec`. Test `test_vwf_font`.

  - Width lint: `python3 -X utf8 tools/vwf.py` lists translated event lines over 352 px or 3 lines (exit 1);
    `check.py` runs it as `test_event_lines_fit`. Calibrated on the in-game clip. Name inserts `{x1B}{xNN}` count
    64 px until the real names are measured. Section 0 lines are not linted (their box is not known yet).

  - Section 0 traced statically to getter 0x90f64 -> dispatcher 0x1a32c -> 0x1affc -> string drawer 0x49a78
    (`docs/re/README.md` §Engine). Not yet seen in-game: the park scene uses event text only. Played the
    hide-and-seek to the end on the marker build: `work/play/mkf/0082.ppst` = free roam after it (marker ISO).
    Section 0 is the town NPCs and shops, after the mansion trip (E7.30 choice "行く／行かない", unmarked).

  - Debug tool started: `tools/debug/warp.py SCENE` (base state `work/states/park.ppst` from `--make-base`, the
    park free roam via `tools/routes/field.txt`). It redirects the vblank-wait call (stub 0xff274, found with
    `tools/stubs.py`) into the game's change-scene function 0x818bc. Scene ids: `tools/debug/scenes.tsv` (713, from
    the table at code 0x14cf28: area, map section, event section; a few named). All 29 area_01 scenes reached
    (`work/qa/a01/sheet*.png`). The `*_dbg.prx` files are the live area code modules, no debug menu anywhere
    (only a `<BATTLE DEBUG WINDOW>` string).

## Open bug
- **After a warp the player is missing / not controllable** (NPCs walk, input does nothing), with default,
  entrance 1/2 and explicit x/y spawn. Mirroring the map-exit caller's pre-writes (0x190d4e, 0x190d58, 0x190e38..3a,
  0x11def8 = 0x2d3) didn't help. Next ideas: compare RAM around 0x1908fc (leader byte, set to -1 by callers and
  from the scene table after load) and the struct 0x190e90 between a real door transition and a warp; or warp
  from a state taken in an ordinary map (not the hide-and-seek event scene 12); or find the exit records in the
  map section (args scene/dir/entrance/x/y as ints) and copy a real door's values.

## Next
1. Finish the warp (player control, above), then name scenes per area and write the "regen all states" command.
2. Then confirm the section-0 renderer in-game (exec watch on 0x90f64 / 0x49a78 while talking to a town NPC) and
   find the menu/battle text and the source of the choice "行く／行かない".
3. Maybe a nicer custom 8x16 font later (the game's glyphs are a bit tight: "WMW").
4. System text in BOOT.BIN (~1050 strings), onmem.bin, minigame modules; graphics survey.
5. Glossary from the script, then translate in batches (only after the width gate).
6. Release needs a signed EBOOT: run `tools/build_sign_np.sh`, add signing to build.py.

## Open questions for the user
- Credits (staff roll in BOOT.BIN): keep Japanese or translate? (default: leave)
