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

- 2026-11-26 (session 4): **warp fixed.** 0x1908fc is the scene-entry script index (loader 0x15388 runs entry
  script [idx] when idx < count, table stride 16); the park leaves 99 = none, so the new map loaded with no player.
  `warp.goto` now writes 0 (`--entry N`, -1 = none). `warp.py SCENE --walk up` adds a control shot: all 29 area_01
  scenes show the player and move (`work/qa/a01w/sheet*.png`). Scene 12 with entry 0 replays the opening card.
  - Section 0 confirmed in-game: town NPC talk = 0x90f64 -> 0x1a32c -> 0x49a78, VWF works there, same 352 px
    line, `{w}` pages of 3 lines. `vwf.lint` now checks S lines too (test `test_lint_pages`). Marker build with
    VWF: `build/markers_vwf.iso` (100-char markers; deleted 2026-11-27, rebuild with `--markers`), base state `work/states/park_mkvwf.ppst`.
  - **Module text extracted**: `tools/prxtext.py` finds the strings in `area_XX_dbg.prx` as relocation targets
    (pointer words, lui+lo pairs) on SJIS text; 524 rows `M<vaddr>` added to `script/area_XX.csv` (310 in area 5:
    shops, bank, casino, store hours; choices like M23a4c/M23a54 "行く／行かない"; `{x03}` messages = treasure chests,
    locked doors). Build: strings repacked into their pool, overflow goes past the segment end (`prxtext.grow`:
    .bss becomes file zeros, filesz = memsz grows); every reference re-pointed. Keep `{x03}`, `%d`/`%s`, `{x0D}`,
    `{w}` (build asserts). `tools/prxcheck.py ISO STATE AREA` follows every reference in RAM after the PSP loader
    relocated it: 434 refs in areas 1/2/3/5 of the marker build all hit their text (areas 2/3 grown). Grown modules
    play the same as the originals (`work/qa/growmk/cmp.png`). Not yet seen on screen (no route to a menu yet).
    Missed on purpose: ~30 jpscan hits that are code noise; "……" at area_01 0x1efc8 and "　×　"/"　＝　" in area 5
    are not reference targets (check if they show up in-game).

- 2026-11-26 (session 5): **M text on screen.** All 83 area-5 scenes warped on the marker build
  (`work/qa/a05/sheet*.png`, states `work/states/a05/N.ppst`). Shop scene 253 (talk to the shopkeeper: left 22, up
  40, circle x3) shows `[M70088] / [M70090] / [M7009c]`. The choice line routine (BOOT 0x728b4, docs/re §Engine)
  spaced options by byte count; now VWF-spaced (`vwf.EDITS`, checked with long English: no gaps, clip at 432).
  `vwf.lint(boot, prxs)` checks M lines (352 px, `{x0D}` = line, `{w}` = page) and choice lists that fit one line in
  Japanese (`prxtext.choices`, options + " / " <= 344 px); test `test_lint_choices`. A base state is per build: the
  file table in RAM points to that ISO's sectors (a state from another build crashes on warp).
  - Japanese lines the lint would flag if kept as they are (translate around them): S512 (area 4, 4 lines),
    S219 (area 5 casino rules, 384 px: maybe a wider box), S36 (area 13, literal "xFF" text) and M29530 (area 13,
    literal "0xff" text): the original has typos where a `{w}` was meant; write `{w}` in English.

  - **Translation started.** `tools/batches.py` (the skill's batch tool fitted to the CSVs): split/check/merge,
    wraps English to 352 px with the VWF widths (no lone last word), S lines that repeat an event line get its
    English without `{w}`; `test_shipped_english` gates commits. `tools/terms.py` lists recurring terms.
    `glossary.md` seeded (cast, places, terms; Hepburn without macrons: Yuno, Zengo). **Area 1 fully translated**
    by the controller as the pilot (b001-b005 in `work/tl/`, 598/598 lines): opening, haunted mansion, Delacroix
    dream dungeon, New Orleans NPCs. In-game: opening and store NPC talk checked (`work/qa/pilot2`,
    `work/qa/a01en/uz.png`).
  - **NPC talk was monospaced** (one char per call, x += 8): fixed in `vwf.EDITS` (docs/re §Engine). Base states
    are per build: after each build run `warp.py --make-base --iso build/tengai4_en.iso --base work/states/park_en.ppst`.

  - **Pilot rewritten after user review** ("not very idiomatic"; worst: kids calling Raijin "Raijin" to his face,
    E143.2 "is Raijin's teacher"). All 433 area-1 lines redone for natural English; `glossary.md` style rules now
    list the patterns (name -> "you", fewer "right?", no "Then" filler, fewer ellipses, restructure freely). The
    batch glossary check no longer requires character names in the English (it pushed the third-person lines).

- 2026-11-27 (session 6): **Area 2 translated** (Alaska: Anchorage, Fairbanks, Nome, Ice Palace, Red Bear's death,
  Ann/Jenny/Alisa letters, fortune-teller prophecies; b006-b013, 817 lines with S twins). New glossary names (Muriel,
  Sterling Blizzard, Denali, Torai [reading unconfirmed], Flare Fox, letter girls, Zengo Shogetsuin). `prxcheck` on
  area 2: refs OK. Not seen on screen (warp to scene 29: NPC talk did not trigger).
- **Area 3 translated** (Montana/Oregon: Seattle, Yuno joins, Candy and Candy Town, Portland, Manto at Lake Tahoe,
  Skull Tank; b014-b028, 1516 lines with twins). `batches.py reuse bNNN` fills lines whose JP an earlier batch
  translated (the Ann/Jenny/Alisa letters repeat in 8 areas) and prints the rest; new English goes in
  `bNNN.add.tsv` (check/merge read both). `prxcheck` area 3: 74 refs OK. Puns adapted, not kept literally (Zengo's
  ゲイ/芸 = "gay" in the old sense; Manto's ござる/猿 = "presume"/"primate"; shiritori = stuck on X).
- **Area 4 translated** (California: San Francisco/Japantown/Chinatown, Alcatraz, Hollywood and Ron Terry, Geisha
  Robo vs King Manto, Yumemi joins, epilogue lines; b029-b048, 1952 lines with twins). Torai confirmed by his full
  name ワン・モア・都来 = "One More Try". `{x1B}\n` in shop lines is a number insert (byte 0x0A is its parameter):
  kept mid-page, never at a page end (wrap strips page-end `\n`). `prxcheck` now tries more code windows to find the
  module (area 4's first window was not unique): area 4 33 refs OK.
- **Area 5 translated** (Arizona/Nevada: Las Vegas building game, casino, bank, market, school/letter-girl
  sponsorship, shops, Phoenix/Tombstone, Appetit, Clinton gang, Ace = Cherry Earps; b049-b066, 1742 lines).
  `prxcheck` area 5: 349 refs OK. Seen on screen: shop scene 253 (`work/qa/a05en/c.png`, "Buy / Sales / Leave").
  Not yet seen: the shop schedule screen (S342-type base text + `X: Open/Off` M overlays: if the overlays are
  drawn at JP positions they may not line up), the building price list (`Japanese rest.   $`) and the market table
  (`%2d %3d x %2d = %5d`): space-aligned columns, VWF spaces are narrow. `{x1B}` + one parameter character
  (`.`, `!`, `"`, `#`, `$`...) are number/name inserts: kept together. Puns adapted (Dracula "D" = "Dumpy",
  Mu's riddles replaced where the Japanese pun can't carry, "fathead" for スマート).
- **Area 6 translated** (Texas/Mexico: Magoo and the Alamo, Sun Crusaders, General Custer, Dr. M's betrayal, Skull
  Beat/Death in Dallas, Flame Tequila, Magoo's death; b067-b075, 1005 lines). The one invalid stray byte in the
  original (`{x98}t`, E306.7) is dropped in English (`batches.FREE`). `prxcheck` area 6: 5 refs OK.
- **Area 7 translated** (Mexico: Bob the Jamaican bobsled coach, Romero's museum, zombies, Belladonna, Scar Wolf =
  Balam and Yuno's farewell; b076-b086, 1076 lines). `prxcheck` area 7: 6 refs OK.
- **Area 8 translated** (Minnesota/Chicago: chicken curse on Zengo, Kamon the robot, Dr. M's six traps, DEVO,
  Lulu, Rushmore; b087-b093, 746 lines). `prxcheck` area 8: 24 refs OK.
  - **Fix**: `batches.wrap` re-flowed module labels and tables (collapsed column spaces, dropped trailing spaces
    in "Raijin's HP "). M lines without `{w}` whose lines already fit are now kept as written; all batches
    re-merged (27 entries changed, areas 5/8 tables). The Write tool strips trailing spaces: labels that need one
    are fixed with a script.
- **Area 9 translated** (Detroit/Indianapolis/New York lead-in: Karube's castle, Seiya's death, Yuno's trial and
  War God's Descent, Yumemi taken; b094-b097, 441 lines). `prxcheck` area 9 (scene 498): its only 2 refs (the
  fortune-teller choice M2e144/M2e14c) read as non-pointers in RAM, **same on the JP ISO**: that pointer pair is
  overwritten at runtime in this scene, not a build fault.
- **Area 10 translated** (Atlanta/TV Castle: TV Man, Dark Exercises, Tim and Dr. Brown, Magoo's death, Jenny's
  inventions, Memphis, Madame Villa; b098-b108, 1043 lines). prxcheck area 10 (scene 583): 8 refs, 0 wrong.
  The hidden-message puzzle (S411 letter grid + S417 arrow grid, read by following the arrows from the top left)
  is rebuilt in English: "FIRE CLAN PUSH 3RD PILLAR FROM RIGHT" in full-width letters so the 10 columns line up
  with the arrows. `batches.py` now accepts full-width A-Z/0-9 and the arrows. **Not seen on screen yet.**
- **Area 11 translated** (New Orleans: Rascal House flashbacks, Dave's drug, Zengo leaves, Seiya joins, Yumemi's
  mind / Brain Dungeon, Delacroix; b109-b111, 340 lines with reuse). Area 11 module has no text refs (scene 631).
- **Area 12 translated** (New York: Norma Jean, red rain, Sanetomo's four acts, Absolute God, Zengo's return as
  "Mysterious Shadow", ending epilogue and "Far East of Eden" legend; b112-b113, 240 lines with reuse). Warps to
  scenes 539/543/550 run fine, but `prxcheck` finds no area_12 module in RAM there, **same on the JP ISO**:
  M19114-M19584 (act choice, final message) are unchecked until a state in the right scene exists.
- **Area 13 translated** (PSP side story: Ace loses his mask and becomes Cherry Earps again, Fist of Fury revival;
  Zengo as "Mister White" with Julia, Ruth and Mika in DC/Baltimore, Beast Tower, Ornis the Jet-Black; b114-b117,
  388 lines with reuse). prxcheck area 13 (scene 671): 48 refs, 0 wrong. Puns adapted: kata-rosu -> "choked up /
  chuck roast", kurou/crow -> "eating crow", cat/yatto -> "purr-fectly". Two stray literal "xFF"/"0xff" strings in
  the JP (S36, M29530) dropped.

- **Area 14 translated** (Salt Lake City picture-book story: John's blue disease, Stewart's magic paint, the
  painted girl {x1B}{x0F}, Cynthia and Pip-Pip-Poo; Adam and the Vimana; Karube's invitation; b118-b123, 613
  lines with reuse). **The whole event/area script is now translated: 12,517 of 12,517.** prxcheck area 14 (scene
  645): 5 refs "wrong" (M2cab8-M2e068), **same on the JP ISO**: the module is matched at another address in that
  scene, not a build fault.

- 2026-11-27 (session 7): **menus and battles.**
  - BOOT.BIN text in `script/boot.csv` (`B<vaddr>`, 1992 strings: equipment, items, spells, arts, key items,
    menu help/labels, places, warp list, guild, field/battle messages, enemies, action table, debug, staff roll).
    Translated: everything but the staff roll (1775/1992). `tools/boottl.py todo|merge|check|uses`; widths per
    table (widest Japanese of the same role; equipment name column measured 96 px). Build moves strings and
    re-points every reference (`prxtext` on BOOT.BIN, `script.BOOT_OPTS`); test `test_boot_strings_move`.
  - Graphics: onmem.bin section 3 holds the Japanese menu/battle art (menu tabs and sub-buttons, battle commands,
    HUD names, status/element badges, ATK/DEF/SPD, status-screen banners). `tools/gfxmenu.py` redraws them into
    `gfx/en/`, the build re-compresses them into the same slots (`tools/lz.py`, `tools/tex.py`, `tools/png.py`).
  - Seen in-game (cold boot, `tools/debug/poke.py 0x192ad8=01` opens the field menu even in the prologue): all
    menu tabs, equipment, AI and system settings, status page, HUD, battle message bar ("Raijin's attack fell").
  - Story renames to fit the 96 px item column: Come Back, Hip Shaker, Heaven's Wrath (glossary updated).

## Next
-2. User report 2026-11-27 (screenshots `screenshot-2026.11.27-11h17.4*.png`): leaving the haunted mansion, the
   night-forest layer (scene 16) drew over the mansion front during "Huh?" (E76.2), the burning mansion was missing
   under the eyes, then the game hung on Yumemi's drawing ("I LOVE RIZING": original JP art, area_01 tex 150_13, not
   anti-piracy). NOT reproduced headless: the mansion -> eyes -> Red Bear -> village -> altar -> pinky-promise chain
   plays the same on EN and JP, slow or fast mashing (`work/qa/c8p_*`, `c8f_*`; states `work/states/c8_en.ppst`,
   `en_mansion*.ppst`). BOOT RAM footprint only +0x160.
   Batocera (PPSSPP v1.20.4, same ISO md5): user's state copied to `work/bato/stuck.ppst` (at "Sam! Run!"), their
   in-game saves (New Orleans 0:07:32, in the mansion corridor) to `work/bato/SAVEDATA/`. Loading the state headless
   reproduces it, so it is game state, not the renderer: the eyes-cutscene sprites (objects 144-150 at 0x1a9500,
   stride 0x70, texture 0x08f20d00 = area_01 sec 73 canopy; smoke 0x08ef8480) are drawn from the start of E76 and
   never hidden; later their stale texture address holds sec 150 ("I LOVE RIZING"), drawn over the altar scene while
   the dialogue goes on (not a hang). RAM code/strings/module match today's build (not an old-build state). Copying my
   RAM into theirs (module .bss, 0x18f000-0x193000, sprite table) does not clear it; nothing reproduces from their
   save via warps, menus, battles or fleeing. Natural replay from the save (user: "loaded the save and walked
   through"): `work/play/nat` (EN) and the same inputs on JP (`work/play/jpn` + `tools/debug/poke.py` with
   `log.tsv` routes) stay frame-identical up to the parlor-side storage room (scene 5, chest, stair hole); the
   "pitch black" event E103 and the candelabra pickup not triggered yet. 2026-11-27: full natural run from the
   0:07:38 save (slot 2) on EN, `work/play/sav2`: E103 fires walking RIGHT into the stair hole from its top-left
   corner; candle = parlor right table, examined from its left side facing right (from above: nothing); party wiped
   once in the rune room (revive in the hall, S118); coffin E126, exit, eyes cutscene, Red Bear, altar, pinky-promise
   picture, control back: NO ghost layer, no stuck picture. States: `work/states/en_pitchblack|en_candle|
   en_basement|en_passedout|en_eek_natural.ppst`. Not reproduced; the user is replaying from a new game on the Mac
   to catch it with save states. The user's "blocker" = the pinky-promise picture staying up (same stale-sprite
   layer). Here it clears by itself after ~9 s and with circle/cross/triangle/start mashed. The user's shot at
   "Huh?" already shows the sec 73 canopy over the mansion; ours is clean. Sweep: circle mashed every 1..90 frames
   from `work/play/sav2/0222.ppst` through the exit, teal count (scratchpad teal.py; user 1178, clean 0-17):
   never reproduced. Next: a state of the user's from before the exit, or run my coffin state on their emulator.
-1. Open from session 7: (a) battle command bar seen in English in the mansion rat fight (`work/play/en1/0058.png`).
   (b) Staff roll (B182f20..B18534c) untranslated: needs sourced romanizations (∃/∩/∀ are glyph stand-ins for
   kanji the font lacks). (c) Title logo stays Japanese (D7). (d) Item list, shop,
   magic and arts lists not seen with contents (prologue inventory is empty). (e) "御用" on battle.bin lanterns
   left as a prop.
0. User's bigger playtest of the full script (asked for after the area-1 rewrite). Then a whole-script
   consistency pass (names/spells across areas, repeated E/S twins), `docs/style-reference.md`, `docs/synopsis.md`.
   Unsure in the glossary: カルベ (Karube?), item names (グット丸 = Good Pill must match the BOOT.BIN item table),
   spell names vs the BOOT.BIN spell table. Not seen on screen: area 10 puzzle grid (S411/S417), area 5 tables,
   painted girl's name lines in area 14 (E13.25/E19.16 split "My name is" / "...that's me!" around the name).
1. Name scenes per area and write the "regen all states" command (warp every scene, save a state each).
2. See a vertical choice menu (area 5 lists too long for one line, e.g. M70178..; or the bank 入金 / 引き出し...)
   and the area-5 tables (`日本料理店　　 $`, opening days: pointer arrays without a NULL) and measure them. Then
   menu/battle text: jpscan finds many SJIS runs in onmem.bin, battle.bin, battles.bin, subs.bin, syss.bin (mostly
   noise; not sorted yet).
3. Maybe a nicer custom 8x16 font later (the game's glyphs are a bit tight: "WMW").
4. System text in BOOT.BIN (~1050 strings), onmem.bin, minigame modules; graphics survey.
5. Glossary from the script, then translate in batches (only after the width gate).
6. Release needs a signed EBOOT: run `tools/build_sign_np.sh`, add signing to build.py.

## Open questions for the user
- Credits (staff roll in BOOT.BIN): keep Japanese or translate? (default: leave)
