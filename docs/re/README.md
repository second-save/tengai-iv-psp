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
- 0x4bed0(code, buf, type): glyph fetch. Type 0 = kanji (table 0x149080[0], 32 B a glyph), 1 = ASCII
  ([1], font at code 0x1271f8, 16 B a glyph, index = byte - 0x20 via 0x4bd70, missing -> 0xbf/0xdf). Expands 1bpp
  to 4bpp with fg 0x1932c8 (6 in dialogue) and bg 0x1932c4 (0). Its 4 callers ignored the return value.
- 0x49a78(str, dest, x_px, y, stride_px, rows): draws a whole string at once (fill 0x4990c first). 134 callers:
  menus/labels; in dialogue it draws the ☆ prompt.
- 0x49eac: event window setup; measures lines (u16 units) only for the box clear rect at 0x4a6a4.
- **VWF (done 2026-11-26, `tools/vwf.py`):** 0x49700 rewritten as a pixel-x blit that skips colour-0 pixels;
  0x4bed0 exits through a helper (in the blit's spare words) returning the ASCII advance from the width table at
  font+0x700+index; typing loop and 0x49a78 keep x in pixels (kanji +16); the event box clear covers the whole
  line. Verified in-game: ASCII + kanji mixed, 3 lines, JP unchanged. **Width gate: event box line = 352 px**
  (`work/qa/vwf_en`: about 57 chars of mixed text). 0x49a78's ASCII path works (NPC talk, below).
- **Section 0 path (static, 2026-11-26):** the area loader (0x7f9fc) passes the section-0 pointer (kept at
  0x2092c8, events at 0x2092cc) to 0x90e58, which fills a pointer table at 0x218098 (0x493 slots). Only reader:
  the getter 0x90f64(index). Its 42 callers (0x956d4..0x963a0) follow the pattern
  `if flag(N): 0x19c80(); 0x1a32c(S[idx]); 0x1b134(); 0x19d4c()`. 0x1a32c is a message dispatcher (jump table);
  0x1b134 -> 0x1affc, which calls the string drawer 0x49a78 (0x1b030/0x1b06c/0x1b0a8). So NPC talk probably draws
  whole pages via 0x49a78 (VWF already patched there), not the typing loop. **Confirmed in-game (session 4):**
  store NPC (scene 19, `work/states/talk19.ppst`) -> area-module code calls 0x90f64(0x4d) -> 0x1a32c -> 0x49a78
  from 0x1a83c; marker `[S77]...` drawn with VWF, clipped at x~428 (starts x 80): same 352 px line. `{w}` = new
  page, 3 lines a page (`vwf.lint` checks S lines that way). In the park scene
  (hide-and-seek, all 4 kids found) no section-0 string is read: kids use event text. Section 0 = town NPCs, shops.
- **NPC talk types one char per call (session 5)**: putc 0x1a7e4(c1, c2) draws a 1-2 byte string at the cursor
  (x 0x190e0e, y 0x190e0c) through 0x49a78, then did `x += strlen*8`: English came out monospaced (8 px cells) and
  clipped ("back [when]"), which the session-4 marker check missed. printf 0x1a874 has the same tail. Now both set
  x to the drawer's end x (v1, kept at 0x10(sp) across the relocated `jal strlen`), and the drawer's pre-draw clear
  (0x4990c, x in 4 px units) rounds x up so it no longer eats the previous glyph's right edge (`vwf.EDITS`).
  Checked: `work/qa/a01en/uz.png` (S77, store scene 19: left 12, down 8, circle).
- The "行く／行かない" choice (E7.30) shows no marker: it is not in the area scripts nor as SJIS in BOOT.BIN.
  It is module text (M ids, `tools/prxtext.py`). **Choice line (session 5)**: BOOT 0x728b4(list) takes a
  NULL-terminated array of string pointers in the module (`prxtext.choices`) and draws "a / b / c" on one line under
  the message (seen: shop scene 253, 買う / 売り上げ / やめる, `work/qa/shopjp/d.png`). Each option goes through 0x1a968
  (str, x, y) -> 0x49a78; x was a column (`x = s1*8`, `s1 += strlen`), separator " / " at 0x14abcc. Options start at
  x 8 (screen 88) and clip at the 352 px line. VWF patch (`vwf.EDITS`): 0x49a78 also returns its end x in v1 (v0
  stays 0: its `move v0, fp` returned fp, always 0); the routine keeps x in px and puts the next option at that end
  x. Japanese choices are 8 px tighter per separator (VWF space). Lists too long for one line in Japanese
  (e.g. area 5 感情を捨てた　不動の心 / …) must use another (vertical) menu: not seen yet. The selected option shows
  no colour change in headless shots, same on the JP build.
- Relocations: `tools/relocs.py`; `build.patch_code` refuses any patch that changes a relocated word.
  Assembler: `tools/mips.py` (subset, checked against capstone by disassembly).
- `tools/memwatch.py ... ADDR --exec` breaks when code runs (ADDR a code offset); `tools/peek.py` dumps RAM.
- **Line/buffer limits** (applied by `build.BOOT_PATCHES`; not what the crash was): a text-window config at 0x19808..0x19880
  sets {+0x14 = 0x200, +0x16 = 0x40, +0x18 = 0x160} and allocates 0x2520 bytes (0x197b8); same constants recur at
  0x1a880, 0x1a96c, 0x1a9dc, 0x1b074/0x1b0b0/0x1b0ec, 0x1b3f0, 0x1b450, 0x1b544, 0x1b64c. The machine patch raised
  0x40 -> 0x6c (chars per line), 0x160 -> 0x200, 0x150 -> 0x1c0, 0x2520 -> 0xa200. Its English runs to 72 bytes per
  line in section 0 and 65 in events (JP max: 48 / 44). build.py applies the same bumps, except that the machine
  patch's 0x1a988 edit (an `andi a3` overwritten with `t0 = 0x200`, then t0 reset to 0x160 two lines later) is a
  misplaced write: ours goes to 0x1a998. What 0x160 is exactly (bytes per message, or the 352 px line width) is not
  proven yet; the bumps boot fine with 70-char markers.

## BOOT.BIN text and graphics (session 7)
- BOOT.BIN strings are relocation targets like module text (`prxtext`, `script.BOOT_OPTS`): 6 LO16s keep their
  base register across jumps (all .bss); 4 LO16s at 0x5c73c/0x5c744/0x60c40/0x60c48 form callback addresses
  (0xaabc/0xaaec) with a `lui v0, 1` the nearest-lui search misses: skipped. The loader's own HI16->next-LO16
  pairing confirms every other text reference. Tables: items (name, desc), spells (abbr, name, desc; base
  0x1227fc, 24 bytes; abbr only feeds an existence check at 0x71568), arts (name, desc).
- Field menu: active while byte 0x192ad8 > 0 (handler table 0x125184). Spell getter 0x2959c.
- LZ (decoder 0x54c4c, `tools/lz.py`): flag byte, 8 items low bit first; 0 = literal; token 0LLLLLdd dddddddd
  (len+3, dist 10 bits), 10LLdddd (len+2, dist+1), 11nnnnnn (n+8 raw bytes), 0xff end.
- Texture packs (onmem.bin, battle.bin sections): 12-byte entries (off, stored, raw), stored != raw = LZ. Texture:
  32-byte header (`tools/tex.py`), CLUT at +0x20 (8888 or 5551), CLUT4/CLUT8, swizzled 16x8, stored width at
  +0x18. onmem stays compressed in RAM and is unpacked at boot (cold boot after editing it). onmem section 3 =
  the menu/battle UI art; battle.bin = spell/art effects; battles/subs/syss.bin = audio.

## Movies (session 12)
- 74 `.pmf` files (PSMF: 2048-byte header, MPEG-2 PS; H.264 480x272 + ATRAC3plus in private stream 0xBD).
  `g0000` = title attract, `g0001` = the NEW GAME opening (Alaska, Red Bear, ~67 s). The original never
  subtitles them. `tools/pmfaudio.py MOVIE OUT.oma` pulls the audio (ffmpeg decodes .oma); whisper-cli with
  `~/whisper.cpp/models/ggml-large-v3.bin -l ja` transcribes it (unreliable over music: check against the script).
- Player (BOOT, low-level sceMpeg): `MpegFileOpen(name)` 0x57460 (debug string 0x149c84) opens the file through
  the file object 0x1c55a4; header parsed at 0x57cb8 into a stack buffer. Decode step 0x556fc: 0x55ef8 takes the
  next buffer of a ring into 0x1c5544, `sceMpegAvcDecode(mpeg, au, 512, &buf, &ok)` at 0x557a0 (no
  DecodeMode call: 8888 pixels), then if ok 0x55140 / 0x55f70 (queue the frame) / 0x56004. Buffers are in VRAM
  (seen: 0x04374000, stride 512 px). 0x1c5558 = frames shown since the movie started (reset 0x55d38, +1 at
  0x56340). Movies are opened as `disc0:/sce_lbn0x<sector>_size0x<size>`: the size identifies the movie.
- **Subtitles** (`tools/moviesubs.py`, lines in `script/moviesubs.tsv`): hooks at 0x55808 and 0x57498 bal into a
  stub in the VWF cave 0x497ec; the routine and pre-rendered 2-bit lines live past BOOT.BIN's segment end. Checked:
  the decoded frame in VRAM carries the line (`work/qa/subs4/vid.png`). The headless emulator draws movie frames
  scrambled in bands (video and text alike); real PPSSPP draws the video fine.
- Session 14: the key is the **sector** (`disc0:/sce_lbn0x%x_size0x%x`, digits after the first 'x' up to '_'):
  sizes repeat (kw64 = kw65, i165e001..007). Lines can have 2+ rows; `box=Y` adds a table row with bitmap 0 that
  the routine fills black from y=Y to the bottom (no bitmap, so no RAM cost), drawn before the line: it hides
  Japanese burnt into the video (opening g0032 lyrics, ending legend ep_the_end). Seen in VRAM: g0032 at 24 s
  (state after 7200 idle frames from boot; frame pointer [0x1c5544] = 0x04374000). BOOT.BIN's heap starts right
  after its segment (RAM past the blob is in use), so keep blobs small. Table rows are 24 bytes: key[8], first and
  end frame, w, h, bitmap (0 = black box), x, y (u16); `area=X,Y,W,H` boxes the opening's staff credits in place.
- Session 17: the frame buffer is in the **VRAM mirror** 0x04200000-0x043fffff (0x04374000), where frames are
  stored swizzled (16-byte x 8-row tiles: pixel x,y at (y>>3)*16384 + (x>>2)*128 + (y&7)*16 + (x&3)*4 for 512 px
  8888). Current PPSSPP's MediaEngine writes so and its hardware renderers read so; linear CPU writes there show
  as noise every 64 px. The routine swizzles when the buffer has bit 0x00200000 and writes through the plain
  address. The repo's headless binary predates that: it decodes linear, so its movies look scrambled.

## Voices (session 13)
- `voice.bin` (file-table index 0x3f) = 3417 ATRAC3plus RIFF clips, 2048-aligned, no header. Offsets/sizes are a
  BOOT table at code 0x10d72c ((u32 off, u32 size) x 3417); getters 0xb6678(file, n) = offset, 0xb6d10 = size.
  ffmpeg decodes a clip cut out with its RIFF size.
- An event message's msg_id (`evsec`, 4th word) is its clip number. 2750 clips are event lines; the other 667 are
  voice-only (no text in the original): battle cheers/heals/revives per character (2470..2557+), incantations,
  art call-outs, the Eden prologue narration (2285..2295), Atlanta TV/radio (1862..1864, up to 173 s), the
  picture-book girl (1525..1592). Many of 2870..3035 are grunts (whisper hallucinates "ご視聴ありがとう…").
- Stream request 0x4dda0(file, n, buf): queue entry in 0x1937b0 (stride 0x50: +0x6e file, +0x70 n). Voice players:
  0xb3188(n) (event lines) and 0xb4ff0(n) (voice-only: battle AI 0xe3770/0xe38a8/0xe3958, tables 0xcc200/0xcc330;
  seen: Blizzard fight plays 0xb47 from 0xe37c8). Battle message queue 0x223424 (70-byte entries, text +0x9e,
  count byte 0x223a34; formatter 0xf06b0) is not shown for plain attacks.
- Frames: libgu (Sony) struct 0x186850 (+0x14 VRAM base, +0x24 psm 3 = 8888, +0x28 fbw 512, +0x2c draw / +0x30
  display offset, +0x44 enabled-state bitmask, +0x48 context with list write pointer at +8). sceGuEnable 0x1c7c,
  sceGuDisable 0x1cd4, set-state 0x3188 (jump table 0x1040c8, pspsdk state numbers), swap 0x1aa0 -> SetFrameBuf at
  0x1b08 (battle and boot). Free padding for stubs: 0xb504..0xb53c (15 words; 0xb500 is a delay slot),
  0x9824..0x983c (7 words). Writing pixels from the CPU into a GE-drawn frame would not show in PPSSPP's
  hardware renderers: an overlay has to be GE drawing.
- Overlay (`tools/voicesubs.py`): no hook on 0x4dda0. At the swap (0x1afc -> `bal` a far trampoline in 0xb504) a
  routine past the segment end scans the newest 16 ring entries for the newest file-0x3f clip that has lines
  (key = ring index << 16 | clip; clips without lines, e.g. a grunt queued with an art call-out, are ignored),
  stamps the start with sceKernelLibcClock, and enqueues a GE list (sceGeListEnQueue + DrawSync) drawing 1-px
  sprite runs (black dilated outline, then white) into the display buffer [+0x30]; it then re-sends TME ZTE ABE
  ATE STE CTE LOE from the +0x44 bitmask. Seen: Blizzard's "Diamond Dust!" (clip 2989, work/qa/vs3/f014115.png).

## Boot route
- Title: cursor starts on CONTINUE; `up` then `circle` = NEW GAME. `tools/routes/` holds the route;
  `play.py work/play/mt --route` replays to the first dialogue (~frame 4300).
