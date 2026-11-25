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
  Copies of many event lines plus more (some carry FF marks too). Not what event boxes show; probably field/NPC
  talk (to confirm: no `[S..]` marker seen yet in the first park scene). Roundtrip exact. The machine patch
  translated it as well, so it is translated like the events (same Japanese -> same English).
- **File table in BOOT.BIN** (~0x115600, 16-byte entries: LBA, size, two name pointers): the game opens data
  files by these, not through the ISO directory. A file that grows is moved to the end of the ISO by
  `iso9660.patch`, so its entry must follow: `build.write_iso` does that. This was the "80-char section-0 marker
  crash": the area file grew past its slot. With it fixed, 70-char markers in every line boot.
- The event box clips each line at 352 px (44 ASCII cells of 8 px); the text past that is not drawn.
- Script ids and codes (`tools/script.py`, `script/area_XX.csv`): `S<n>` section 0, `E<sec>.<n>` event message;
  `{w}` = 0xFF mark, `\n`, `{xHH}` other bytes. Section 0 strings carry `{w}` marks too. Control codes seen:
  `{x1B}{xNN}` inserts a name (e.g. `{x1B}{x0F}`, `{x1B}{x08}`), `{x03}` starts narration lines ("Raijin found a
  letter"), `{x02}`/`{x06}` change speaker/voice mid-message. One stray `{x98}t` (area_06 E306.7) is in the original.
- `build.py --markers` writes `[id]` + the line's `{w}` marks for every line; boots and shows `[E7.6]` (2026-11-25).
- BOOT.BIN 0x11e580–0x1867f8: ~1050 Shift-JIS strings (item/skill descriptions, battle messages with %s/%kd,
  menus, staff roll). Money is ドル (dollars); Jipang (ジパング) appears.

## Engine (BOOT.BIN code)
Addresses below are **code offsets**: RAM = 0x08804000 + off, BOOT.BIN file offset = off + 0x54 (one PT_LOAD at
file 0x54, vaddr 0; it is a PRX, `jal`/`lui` pairs are relocated, so new code must use relative branches or keep
existing reloc slots). `work/boot_code.bin` = BOOT.BIN[0x54:]; disassemble with
`.venv/bin/python $SKILL/scripts/disasm.py dis work/boot_code.bin OFF N --arch mips --base 0`.
`tools/memwatch.py ISO STATE find+N --find TEXT --press circle` logs every PC that reads a RAM byte.
- **Event text** is read in place from the loaded area section (RAM 0x08f8ac3c for E7.6 in the first scene).
- 0x49ec0: event window setup, one of 2 slots at 0x193224 (stride 0x50). Measures the message: ASCII byte = 2
  units, Shift-JIS pair = 4 units, `\n` = +0x12 (18 px) per line; FF counted as marks.
- 0x4b340..0x4bc90: per-frame typing loop. `s5` = x in half-units; rect at sp+0xb8 = {x = s5/2 + win[0x1c],
  y = s6 + win[0x20], w, h = 16}. Shift-JIS: glyph fetch `0x4bed0(code, sp+0x38, 0)`, `s5 += 8`, w = 4.
  ASCII (< 0x80 or 0xa0..0xdf): `0x4bed0(byte, sp+0x38, 1)` at 0x4b9fc, `s5 += 4` (0x4ba18), w = 2.
- 0x49700 (0x148 bytes, -O0 code): glyph blit. Copies rect.w u16 per row from the glyph buffer to
  `dest + 2*(y*stride + x)` (stride = win[4]), clipping x < stride. **Overwrites** (lhu/sh), no OR. One u16 = 4
  pixels (4bpp), so x has 4-pixel steps: ASCII cell 8 px, kanji 16 px (shots agree: "[E7.6]" ≈ 8.3 px/char).
- VWF plan: rewrite 0x49700 in place as a pixel-x OR blitter (x in pixels, shift 4 bits per pixel across 3 u16),
  make the typing loop and the measure in 0x49ec0 advance by a per-character width table (ASCII path), and give the
  pixel x to the blitter. Field/NPC text and menus may use other renderers: check each before translation.
- **Line/buffer limits** (applied by `build.BOOT_PATCHES`; not what the crash was): a text-window config at 0x19808..0x19880
  sets {+0x14 = 0x200, +0x16 = 0x40, +0x18 = 0x160} and allocates 0x2520 bytes (0x197b8); same constants recur at
  0x1a880, 0x1a96c, 0x1a9dc, 0x1b074/0x1b0b0/0x1b0ec, 0x1b3f0, 0x1b450, 0x1b544, 0x1b64c. The machine patch raised
  0x40 -> 0x6c (chars per line), 0x160 -> 0x200, 0x150 -> 0x1c0, 0x2520 -> 0xa200. Its English runs to 72 bytes per
  line in section 0 and 65 in events (JP max: 48 / 44). build.py applies the same bumps, except that the machine
  patch's 0x1a988 edit (an `andi a3` overwritten with `t0 = 0x200`, then t0 reset to 0x160 two lines later) is a
  misplaced write: ours goes to 0x1a998. What 0x160 is exactly (bytes per message, or the 352 px line width) is not
  proven yet; the bumps boot fine with 70-char markers.

## Boot route
- Title: cursor starts on CONTINUE; `up` then `circle` = NEW GAME. `tools/routes/` holds the route;
  `play.py work/play/mt --route` replays to the first dialogue (~frame 4300).
