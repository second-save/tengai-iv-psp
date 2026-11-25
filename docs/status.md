# Status

## Current phase
Phase 1 (recon) done for story text; next is phase 2/3/4 (debug tool, identity build, extraction) and the
engine spike (VWF, line-length limit).

## Done (2026-11-25)
- Repo set up from the fan-translation template: guard hook proven, pre-commit hook path, rom.sha1, headless
  PPSSPP copy in `tools/ppsspp-headless/`, NEW GAME route `tools/routes/newgame.txt`.
- Checked for existing English patches: only machine translations exist (the "Engrish Gugule" ISO here).
- Archive format + BOOT.BIN TOCs cracked; identity rebuild of all 16 archives passes.
- Event dialogue (`tools/evsec.py`) and section-0 tables (`tools/textsec.py`) parse and repack byte-exact.
- Marker build (area_01 only, scratch script): event markers show on screen; the JP engine draws ASCII itself.
- Rulings D1-D6 recorded in `docs/decisions.md`.

## Next
1. `tools/build.py`: rom check, extract archives from the ISO, rebuild, re-point TOCs, write a plain-ELF EBOOT,
   patch the ISO; identity test (no edits -> same files) as a pytest.
2. `tools/extract.py` -> `script/` (one file per area: event messages + section 0 strings, with ids, FF marks
   shown as a code, e.g. `{w}`), roundtrip test.
3. Find what section 0 is used for (talk to an NPC in New Orleans with markers on both tables).
4. Engine spike: find the glyph draw / advance in BOOT.BIN (MIPS) for the VWF; find the line/buffer limit that
   crashed the 80-char section-0 marker build.
5. System text in BOOT.BIN (~1050 strings) + onmem.bin + minigame modules; graphics survey (location cards
   have a Japanese subtitle under the English place name; title logo; opening movie subtitles?).
6. Debug tool (warp to scenes) before translation QA.
7. Glossary from the script (characters, places, items), then translate in batches.

## Open questions for the user
- Credits (staff roll in BOOT.BIN): keep Japanese or translate? (default: leave)
