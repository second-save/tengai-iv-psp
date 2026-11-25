# Reverse-engineering notes: Tengai Makyou: Daiyon no Mokushiroku (PSP, Hudson/RED/Caravan 2006)

## Disc
- `rom/tengai4_jp.iso` (sha1 in `rom.sha1`). `PSP_GAME/SYSDIR/EBOOT.BIN` is encrypted; `BOOT.BIN` beside it is the
  plain ELF of the same program. A plain ELF placed as EBOOT.BIN boots in PPSSPP (the Google-Translate ISO does
  that); release must re-sign (`sign_np`, as in benkei-gaiden-psp `tools/build_sign_np.sh`).
- `rom/tengai4_mt.iso`: the 2024 "Engrish Gugule" machine translation. Used only as a map of what changed:
  it touches the 14 `area_XX.bin`, `onmem.bin` (font-ish block at 0x1717f0, 27 KB) and BOOT.BIN (171 small code/
  TOC edits). Its items/skills/battle/menu strings in BOOT.BIN are still Japanese.

## Archives (`tools/arc.py`)
- `area_01..14.bin`, `onmem.bin`, `battle.bin` (and more: `tools/toc_scan.py` lists 34 tables) are runs of
  2048-aligned sections. Each archive's TOC is (offset, size) u32 pairs in BOOT.BIN, table offsets in `arc.TOCS`
  (area_01 at 0x105c00). Rebuilding with `arc.build` + `arc.put_toc` is byte-identical for all 16 (tested).
  Sections can grow: later sections move and the TOC follows (the machine patch did the same).

## Text
- Encoding: Shift-JIS; ASCII bytes render natively (narrow fixed-width font, about 6 px per character).
  `\n` = line break; the box shows 3 lines (longer messages page).
- **Event sections** (`tools/evsec.py`): what dialogue boxes show (proven by marker build, `[E7.3]` on screen).
  200 sections over the 14 areas, 5033 messages, 361 KB. Records (text, blobA, blobB, msg_id); blobs are u16
  timing lists ending 0xFFFE; a lone 0xFF byte in the text is a timing mark (27147 in all). The marker build
  kept the FF count by appending the marks at the end: text then typed out in steps. Roundtrip exact.
- **Section 0** of each area (`tools/textsec.py`): u32 offset table + strings, 6946 strings, 298k JP chars.
  Copies of the event lines without FF marks, plus more. Not what event boxes show; probably field/NPC talk
  (to confirm). Roundtrip exact.
- A marker build with 80-character lines in section 0 crashed while loading the area (line or buffer limit:
  find it in the engine spike). Same-length markers load fine.
- BOOT.BIN 0x11e580–0x1867f8: ~1050 Shift-JIS strings (item/skill descriptions, battle messages with %s/%kd,
  menus, staff roll). Money is ドル (dollars); Jipang (ジパング) appears.

## Boot route
- Title: cursor starts on CONTINUE; `up` then `circle` = NEW GAME. `tools/routes/` holds the route;
  `play.py work/play/mt --route` replays to the first dialogue (~frame 4300).
