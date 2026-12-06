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

- 2026-12-01 (session 8): **staff roll and title subtitle** (D7 amended, D8). BOOT.BIN is now 1992/1992.
  - Staff roll = game mode 5 (mode word code 0x148ff8; mode table 0x148ffc; 6 = THE END movie). Test it from any
    fresh base: `tools/debug/poke.py work/states/park_en.ppst 0x148ff8=05000000 --route "50000 -" --every 600`
    (about 50,000 frames; the movie after it has Japanese burnt into the video, out of scope).
  - Lines: table at 0x1853c4 (799 pointers, blank = 0x182f1c), each drawn by 0x49a78 into its own 512x16 strip
    at x 0, so the layout is padding. `tools/staffroll.py script/staffroll.tsv` pads the English to the Japanese
    positions with full-width spaces: the drawer's clear counts 8 px per ASCII byte and a line over 128 units
    (512 px) clears past its strip into the next heap block (asserted). One line (B183758, Chisa Yokoyama) gets the
    painted girl's player-given name (0x18f540) written into bytes 10..19 at runtime; its fill string 0x186094 is
    patched to ASCII spaces (`build.BOOT_PATCHES`) so odd-length names leave no half character. Checked: whole roll
    (`work/qa/staff11`), name line with no / kana / 3-letter ASCII name (`work/qa/staff_*`).
  - Title: "Far East of Eden" beside 天外魔境 in onmem 01_14 (`gfxmenu.texture_logo`), `work/qa/title/final.png`.

- 2026-12-03 (session 9): **leftover-Japanese scan** of `build/tengai4_en.iso` (Dec 1 build).
  - Text: `jp_left.py --sjis --orig` on every file. Area archives/modules, onmem.bin, battle.bin, EBOOT: only code
    noise (EBOOT's 9 hits are UTF-8 debug strings). **Untranslated real text, all in minigame modules (never
    touched, nor by the MT ISO):** `money_dbg.prx` 0x1453c.. (31 market-news lines), `bj_dbg.prx` 0x1865c.. (11 help
    lines), `roulette_dbg.prx` 0x17f64.. (25 bet names/prompts), `poker_dbg.prx` 0x1bc10.. (8). `face_dbg.prx`
    0x180e0.. is the name-entry NG-word list (not shown; keep). PARAM.SFO TITLE is 天外魔境 第四の黙示録 (XMB).
    Runs split at ー, so the bet/help strings are longer than listed.
  - Graphics: texture packs dumped for every archive (6069 unique; minigame .bin files are one pack each, same
    format as onmem). Japanese found: chapter captions `area_01_008_14` (1893年 ルイジアナ州 ニューオリンズ) and
    `area_02_008_07` (1899年 アラスカ), 352x32; the game's own English captions sit beside them at 192x48.
    Torai's intro picture `area_02_095_06` (都来 banner). Minigames: sumou (はっけよい, のこった!!, 勝ち, 負け,
    次の取り組み), takara prize panel (特等/1等-5等, 残り回数), robo (ゲイシャロボ 対 キングマントー banner, 宇宙一
    町内一 banner, two 本日の格言 captions), money legend (食品 木材 電子 鉄鋼 娯楽, entries 00 and 04), face
    name entry (名前を入力して下さい, ギャグを入力して下さい, kana grid: needs an input decision). bj, poker,
    roulette, puzzle art is already English. onmem: menu/HUD English; 003_05 small loading logo is the JP logo
    without the subtitle (same ruling as the title?).
  - Full pass over the other 5,785 unique textures (`tools/texdump.py ISOROOT OUT`, `tools/minidump.py`,
    `tools/texsheets.py` -> `work/qa/gfxsurvey/sheets/s001..s119.png` + `index.tsv`; 10 reviewer agents, every
    "sure" hit checked at full size by me). **Japanese in map/scene art** (all variants share the base name):
    `area_03_144`/`145_03` 笑 scroll; `area_03_151` room tags 姫 / 桧風呂 / 殿 (women / cypress bath / men);
    `area_03_200` bathhouse 禅 / 剛 banners + ゆ noren; `area_04_064` sumo hall "DoSKY! どすこい" + two vertical
    kanji banners (満員御礼?); `area_04_088` 王 shogi piece; `area_04_092` Chinatown 電影 / 漢方 boards;
    `area_04_108` 宝くじ booth; `area_04_462_17` 馬鹿 (small effect); `area_05_052_10` 和 fan + 食 tags,
    `_13` 中華 round sign; `area_13_046` 禅 MEAT 剛 shopfront; `area_14_086` zodiac-kanji medallions (卯 酉 寅...);
    `battle_222_01..05` 御用 lanterns. "Maybe" hits checked by sample: hide banners are tribal pictographs, small
    plaques/posters are Latin. Sections that failed `tex.unpack` are still unseen. Most of these are Japanese
    props in Japanese-themed places (Jipang town, bathhouse, Chinatown): ask the user which to redraw.

- 2026-12-03 (session 10): **prop signs, chapter captions and minigame art redrawn** (`tools/gfxprops.py
  [--show|--orig]` -> `gfx/en/<file>_<sec>_<entry>.png`, previews in `work/gfx/props/`). Build: `tex.put_pngs`
  now runs on onmem, on every area archive after `script.apply`, and on the minigame packs `build.MINI_FILES`
  (one pack per file, PNG `<game>_00_<entry>.png`, file size unchanged). Test `test_redrawn_textures_land`; the
  identity/grown-line tests point `build.GFX` away (text only).
  - Captions: area_01 8/14 "1893   New Orleans, Louisiana", area_02 8/7 "1899   Alaska" (Liberation Sans Bold;
    seen in-game under the game's red English card, `work/qa/cap1/f002700.png`).
  - Bath area_03 151/0: 姫/殿 tags -> ♀/♂, 桧風呂 -> BATH; the dialogue that named the tags (S431, E153.0,
    M62750 "marked Lord/Princess") now says "the sign with the arrow / the little cross". Seen: scene 88.
    (151/2 is a frame overlay with no text.)
  - Lottery area_04 108/0 and /1 (day, night): LOTTERY board, LOT/TO side board. Seen: scene 227.
  - Minigames: sumou 10-14 FIGHT! / STILL IN!! / WIN / LOSE / THIS BOUT (Anton); takara 08 Grand, 1st..5th,
    09 Draws left; robo 07 GEISHA ROBO vs KING MANTO, 12/13 'Saying of the day: "A talent will see you through!"'
    / '"The pot calling the kettle black!"', 13 ribbons No.1 IN SPACE / No.1 ON THE BLOCK; money 00 and 04 legend
    FOOD LUMBER ELECTRONICS STEEL LEISURE (script names; 4x7 thin capitals `gfxprops.MICRO`, the only size that
    fits "Electronics"); face 01 "Enter a | name.", 02 "Enter / a gag.". **Minigame art not seen in-game yet**
    (no warp route to the minigames).
  - No duplicate copies of the redrawn area textures elsewhere in the area archives (md5 scan).

- 2026-12-04 (session 11): **minigame module text translated** (`script/money.csv`, `bj.csv`, `roulette.csv`,
  `poker.csv`; `script.GAMES`, extracted and built like the area modules). Every string is a pointer-table entry.
  Widget text goes through vsprintf into a 0x40-byte buffer (money 0xfba8, BOOT alloc 0x4dcb4 of 0x64 bytes,
  x/y at +0x40), so the build asserts English <= the Japanese byte length, except money's news: a **ticker** (money
  0xd710) that copies a 22-byte window of the string, scrolls it 1 px a frame and steps 2 bytes every 16 px.
  The "　　" inside the news strings are gaps between headlines (English: 8 spaces). `vwf.lint` skips these CSVs.
  - Seen in-game: casino scene 243 (`work/states/casino_en.ppst`). Blackjack dealer (red dress, right): route in
    `work/qa/casino/bj` ("Bet / Quit", help line, "D-pad: change the amount / Circle: OK"). Roulette croupier (top
    right table): `work/qa/casino/r6` ("How much will you bet? $000000", "Straight Bet (36-1)"). Text is VWF and
    centred right. Poker not seen (needs more than $100; same widget code). Stock-market ticker **not seen**: risk
    that 2-byte steps per 16 px make VWF English jump a few px each step; check it in Smith's office (area 5).
  - The bottom-left roulette wheel in scene 243 is a prop; NPCs wander, so routes need a re-check after changes.

- 2026-12-04 (session 12): **movie subtitles.** User report: Red Bear's voice at NEW GAME is not subtitled. It is
  the opening anime movie `g0001.pmf`; the original subtitles none of its movies. `tools/moviesubs.py` adds
  subtitles at runtime (docs/re §Movies); `script/moviesubs.tsv` has the opening's two lines (54.8-57.4 s "Never
  give up! Even if it kills you!", 57.4-59.6 s "Red Bear!"; whisper heard 諦めるな！死んでも！/ レッドベアー！ over
  music: **user to confirm by ear**). Test `test_movie_subs`. `tools/pmfaudio.py` pulls a movie's audio.
  `mips.py` gained bal/beq/bne/blez/bgtz/lui/sltiu/jalr; `peek.py` reads VRAM addresses.
  - Transcripts of all 74 movies: `work/movies/*.srt` (whisper large-v3; many are hallucinations over music).
    Real speech seen in: g0026 (Yumemi's dream: "兄さん…僕たちは選ばれたんだ"), g0004 (hero song: "愛と根性と努力の
    男 / それは誰だ？ それは俺だ！"), ep_the_end (legend narration: has Japanese burnt into the video). Unchecked:
    g0006/7/13/16/22/24/25/27/28/30/31/32 and the short i*/kw* clips. Identical-size clips (i165e001..007) can't be
    told apart by the size key.

- 2026-12-04 (session 13): user playtest report (Alaska, screenshots + PPSSPP save zip `tengai4_en.psp.sav`,
  unpacked in `work/usersav/`; load route: title, circle = CONTINUE, down x4 = newest slot, circle x3).
  - **One-character strings** were never extracted (`prxtext._is_text` wants 2 Japanese chars): loot 牙 種 羽 歯 胆 骨
    (Fang Seed Feather Tooth Gall Bone) and their sell-list `√` entries, weekdays, items 塔 祭 雪, element names
    火 光 雷 水 風 地 闇 打. Hand-checked list `script.BOOT_SHORT` (prxtext `short=`); 30 rows added to boot.csv.
    Seen: LOOT list "Fang".
  - **Save screen** (system dialog) text is UTF-8 in BOOT file 0x151054..0x151330 (title, 15 chapter areas,
    "<name> Level", play time, full-width digits): `build.SAVE_TEXT`, overwritten in place. Old saves keep their
    Japanese details until saved again. Not yet seen in the dialog.
  - Status screen "NEXTEXP" (game's own English, onmem 03_03) -> "NEXT LV" from the texture's own letters
    (`gfxmenu.texture_03`). Seen. Torai's intro card `area_02_095_06` 都来 plaque -> TORAI (`gfxprops.torai`).
  - **Black screen after Seiya's line in the Ice Palace (scene 50, E202.11): not reproduced.** From the user's own
    save, headless (interpreter and `-j` JIT) plays movie `g0002.pmf` (25 s, Blizzard's flashback, identical to the
    JP file, same sector) and goes on to the Blizzard battle; the JP ISO does the same. The subtitle hooks only
    record the name there. States: `work/states/user_s4*.ppst` (pre-boss room), `user_movie.ppst` (in the movie).
    Asked the user: how long they waited, audio, fast-forward, PPSSPP settings; and to try the JP ISO there.

- 2026-12-05 (session 16): user report: **black screen after Candy's Deadly Love** (area 3, Candy's dressing room).
  Save zip `tengai4_en.psp.sav` unpacked in `work/usersav2/`; newest slot = down x6 in the load list. States:
  `work/states/candy_in.ppst` (room), `candy_battle.ppst`/`candy_b2.ppst` (in the fight), `candy_predl.ppst`
  (Candy HP poked to 60, just before Deadly Love). Talk to Candy: from the room state `120 -;18 up;30 -;10 circle`;
  dialogue needs 10-frame circle presses (emu.py `--mash` 6-frame taps do not advance it). Candy's HP is u16 at
  RAM 0x08a2691c (450 max); she casts Deadly Love when her HP is low: it is a **cut-in movie** (scrambled in headless).
  **Not reproduced headless**: the movie plays, the fight goes on, Candy is beaten, the post-battle talk starts
  (`work/qa/candy/hp60`); no warnings in the full PPSSPP log (`work/qa/candy/log1`); movie files at the JP
  sectors; RAM fine. Headless on macOS has no hardware renderer (`--graphics=gles|vulkan`: "not supported").
  A web report says the machine-translated release (no hooks of ours) also goes black but keeps running there,
  and save + reload gets past it: likely a PPSSPP hardware-renderer issue with this game's movies (sceMpegBase CSC
  into VRAM 0x04374000), same family as the Ice Palace report. Asked the user to try the JP ISO at that point and
  their graphics settings. **User: the JP ISO plays it fine in their PPSSPP**, so it is our patch.
  Headless with `--cpu=jit|ir|jit-ir` plays through too: hardware-renderer only. The movie is shown as a texture
  (CSC into 0x04374000, game draws it into 0x04000000/0x04088000; SetFrameBuf never points at the movie buffer).
  The voice overlay enqueued no GE list during the movie (log1: only the game's list 0x0899ce80). Register use at
  both moviesubs hooks checked (all dead there). Bisect builds for the user (scratchpad `variant.py`, OFF=voice|movie):
  `build/test_novoice.iso` (no voicesubs), `build/test_nomovie.iso` (no moviesubs); both load the user's save.
  **Closed, not a patch bug:** all builds play it in PPSSPP on the Mac; the user plays on iPhone 12 with **Manic Emu**,
  which also breaks other games. Both movie black screens (Ice Palace, Deadly Love) came from it. Advice: the
  official PPSSPP iOS app. In the READMEs' known issues.
- 2026-12-06 (session 16): **v1.0 release.** `build.py` signs EBOOT.BIN (sign_np tag 2, as the collection repo;
  BOOT.BIN stays the plain ELF): needs `tools/build_sign_np.sh` once. Signed build boots to the first dialogue.
  README filled in; `docs/screenshots/` 1_title, 2_dialogue, 3_battle, 4_dialogue.gif (Candy, from the user's
  save). Patch `dist/v1.0/TengaiMakyou4_EN_v1.0.xdelta` (xdelta3 -9 -B 1319403520, 4.2 MB, re-applied and
  compared), zip = patch + README.txt. Visual QA: `work/qa/release/manifest.tsv` (14 sheets: new game to the park,
  load + Candy dialogue + battle), all ok. Not tested on real PSP/Vita.
- 2026-12-06 (session 17): user report (`Tengai4.jpg`; PPSSPP on Odin Portal, Windows and iPhone): **movie
  subtitles garbled** (Red Bear's lines at the end of the NEW GAME opening: noise blocks every 64 px), and the next
  line ("Red Bear!") missing. Cause: the game decodes into VRAM mirror 0x04374000 (bit 0x00200000); current PPSSPP's
  MediaEngine writes the frame there **swizzled** (4 px x 8 row tiles) and its hardware renderers read it swizzled.
  moviesubs wrote linear pixels. Fix: the routine writes each pixel (and the black boxes) at its swizzled offset
  when the buffer has that bit, through the plain VRAM address (docs/re §Movies). The headless binary is older: its
  decoder writes linear (hence its scrambled movies), so headless shots can't show this; check the RAM frame read
  swizzled instead (scratchpad `frame.py`: `work/states/intro_rb2.ppst` = new build in Red Bear's line, clean).
  "Red Bear!" now ends at 60.6 s (the shout runs to ~60.5 s; the movie is silent after). The stock PPSSPP app's
  debugger screenshot fails on macOS ("Could not download output"), and fork states don't load in stock 1.20.4.
  User confirmed the fix in PPSSPP. **v1.0.1 released**: `dist/v1.0.1/` (xdelta SHA-1 9cb73ccd…, patched ISO CRC32
  ce46f26a, SHA-1 98b8782c…); QA gate waived for this build (hotfix, no new tour).
  - User: Red Bear speaks unsubtitled over the black screen after the "1893 New Orleans" caption. It is voice clip 0
    = area_01 S0's line, played with no text box (stream ring entry during the black, `work/states/rb_black.ppst`).
    Two rows for clip 0 in `script/voicesubs.tsv` (S0's English, split at 5.0 s as heard). Seen headless:
    `work/qa/rb_black3`. Other event lines played without a text box may exist: none known.
  - **Voice with no box, all areas** (user: find more like S0). Event voice player BOOT 0xb3188 (NID 0x2d62c3ed)
    and 0xb4ff0 (NID 0x087c9fa4); a boxed message plays its msg_id clip itself unless byte 0x190df8 is set
    (setter 0x193b0, NID 0x1eb2c13c: silent box, voice played by the script). So a direct constant-clip call with
    no setter nearby = voice with no box. Scan (scratchpad `vonly.py`, `silent.py`): modules of areas 1-3, 6, 7, 9,
    11, 12, 14 and 13 BOOT sites. Speech found: E7.0 (done), **area_02 E94.2 clip 143** (Torai over his intro card,
    added; seen `work/qa/e94g` f001515..: states `work/states/e94_battle12.ppst` + Fat Pike HP poke 0x08a2691c=1),
    and two **unverified**: area_06 E55.0 (clip 1117 also holds E55.1; 1118 is empty) and area_07 E109.15 (clip
    1246, 37 s over E109.15-19, the reggae scene; that function sets the silent flag). BOOT's direct calls (104,
    892-895, 1600, 1743, 2874 = E7.24-26, 3037 = E187.26) set the silent flag right after: boxed. Shouts/grunts,
    the 1893/1899 caption narration (2700/2701), the Yuno chant 1824-1829 skipped. Runtime-table calls in area_12
    0x6ec8 and area_14 0x24514 not resolved. Savestates carry BOOT: re-make warp bases after a build that changes
    BOOT before testing overlays.
    **v1.0.2 released** with it: `dist/v1.0.2/` (xdelta SHA-1 3814a9a5…, patched ISO CRC32 400e07c7, SHA-1
    ff12033a…); QA gate waived (hotfix: one subtitle).
  - User: players on **real hardware** (incl. PSP Street) say v1.0.1/v1.0.2 fix nothing. Found: moviesubs wrote
    the subtitle pixels through cached VRAM (0x04174000) with no writeback, so on a PSP they sit in the write-back
    dcache and the GE shows the frame without them (or with scraps, later). PPSSPP has no dcache. Fix: write
    through the uncached alias (| 0x40000000), as voicesubs already does for its GE list and vertices. Checked
    headless: `work/states/intro_rb3.ppst`, frame read swizzled shows "Never give up! Even if it kills you!"
    clean. Reviewed for other hardware-only causes, none found: voicesubs (uncached list/vertices, list in the
    loaded segment), the decode hook (runs after sceMpegAvcDecode reports a frame), LibcClock (global us).
    Signed EBOOT.BIN carries the same code as BOOT.BIN. **Not tested on hardware**; unknown which symptoms the
    players see (movie subtitles only, or Red Bear's black-screen line too).
    **v1.0.3 released** with it and E94.2: `dist/v1.0.3/` (xdelta SHA-1 b1558d38…, patched ISO CRC32 e5a7915a,
    SHA-1 17fffa7f…); QA gate waived (hotfix).
  - User: in Anchorage, going in/out of igloos sometimes shows Red Bear's clip-0 line from nowhere (from a save).
    Cause: stream ring slots are shared by four request routines (type at +0x6c: 0x4dda0 = 1 file+clip, 0x4df40 =
    6, 0x4e0dc, 0x4e278); only 0x4dda0 writes the file field +0x6e, the others keep the slot's old one (0x4e278
    also the old clip). A slot that once held a voice request, reused by another type with n = 0, read as voice
    clip 0; with a different stored key the overlay restarted it. The stream thread writes each request's size at
    +0x74 (0x4e7a0) and clears the type when done (0x4f5b8). Fix: an entry counts only if +0x74 = the clip's size
    in CLIP_TABLE. Checked (scratchpad `stale.py`, idle in scene 53): old code restarts clip 0 on a fake stale slot
    (size 0x1b4), new code ignores it and still takes it with the real size 0xb2e0; the new base's NEW GAME run
    picked up the real clip 0. Warp tests: `vlog.py` (requests per warp), `cyc.py` (in/out loop: the stale slot
    rarely sits in the 16-slot window at a frame swap, hence "sometimes"). Old-code vars 0x26fdc0, new 0x26fdd0.
    **v1.0.4** packaged: `dist/v1.0.4/` (xdelta SHA-1 da0df9ed…, patched ISO CRC32 6aa96c4e, SHA-1 eec21657…);
    QA gate waived (hotfix).

## Next
0. Subtitle the other voiced movies: listen-check each transcript (whisper alone is unreliable), time the lines,
   add rows to `script/moviesubs.tsv`. One line per subtitle, <= 480 px.
   Battle voices too (user report 2026-12-04: lines spoken in battle are not translated, e.g. Seiya joining in the
   Death Skeleton fight in Yumemi's dream, area 1 S212..S241; AI debug string B182be4 "narration CALL", code
   0xec40c). User confirmed: voice, no text (also none in the original). docs/re §Voices: 667 voice-only clips,
   ~590 with speech (battle cheers/heals/incantations/art calls, Eden prologue narration, Atlanta TV/radio,
   picture-book girl). Transcripts (whisper large-v3, unchecked): `work/voice/NNNN.wav.txt` (gitignored, regen:
   cut clips by the 0x10d72c table; `work/voice/match.json` = transcript vs on-screen text).
   **Done (session 14):** overlay `tools/voicesubs.py` (docs/re §Voices), test `test_voice_subs`, 287 lines in
   `script/voicesubs.tsv` (column 5 = the Japanese heard): Yumemi/Yuno/Zengo/Seiya/Ace battle lines 2470-2538, all
   art/spell/Seal call-outs (BOOT English names), weekday missiles, sumo, "the time has come", energy shaft,
   jackpot, misc. Seen: "Diamond Dust!" in the Blizzard fight. Lines skipped because the text is already on screen:
   Eden prologue 2285-2295, Atlanta news/ad 1862-1863 (S202-S214). **Still to do:** listen-check the transcripts
   (whisper only; e.g. 2471-2473 Zengo, 2531-2538 Ace/others are guesses); the song after S217 (1864, timed lines),
   songs 2879/2881/2885; unclear clips 2535, 2887, 2985, enemy calls 2669-2697; the picture-book girl 1525-1592 vs
   her S text; not tested in PPSSPP's hardware renderer (headless is software); field/menu after a line unseen.
   **Session 15** (user: "keep going with the songs and picture-book girl; the video that blocked progression is not
   subtitled; all videos need to be subtitled"):
   - Picture-book girl: nothing to add, every voice-only clip of hers is on-screen text (area_14 S174-S217, E13/E19).
   - Songs subtitled with whisper segment times: TV Man's "It's All Dark, Ma!" (1864, after S217), Candy's song
     (2880), the chocolate "fat" song (2881). On screen already: anthem 2879 (area_03 S145-S149), TV song 2883 (area_10
     S193-S198), Chief Bull 2878 (S237, removed), un-deux-trois chant 2885 (S85-S86).
   - Movies (`script/moviesubs.tsv`): g0002 (Red Bear's "born alone, die alone", the Ice Palace movie) + story
     movies g0004 g0006 g0007 g0016 g0017 g0022 g0024 g0025 g0026 g0027 g0028 g0030 g0031, the opening lyrics g0032
     and the ending legend ep_the_end (boxed over the burnt-in Japanese), art cut-ins i*/kw* (call-out names, the
     weekday missiles i165e001..007). moviesubs: sector key, multi-row lines, `box=Y`.
   - **Open**: listen-check every movie line (whisper only; most uncertain: g0016 "Come in!", g0017, g0025, g0030
     "We did it!", g0004 "primeval wonder"); no speech found / unclear: g0003 g0013 (robot song, lyrics garbled) g0015
     ("か、カレン"?) g0020 g0031 end, kw69 kw90 kw91 i177e001; music only: g0000 g0008-g0011 g0014 g0018 g0029 g0033
     kw50 i159 i161 i185* i200. Opening staff credits: English in black boxes (`area=X,Y,W,H`, times measured from
     the frames), seen in VRAM at 17/25/40/50/64/72/97 s. Art cut-ins: if the
     game also plays the voice clip, its voice subtitle and the movie line would overlap (not seen).
     Workdir: `work/movies/v2` (VAD), `v3` (no VAD, best), `v4` (low VAD); `work/voice/v2` (songs).
Map props in Japanese-themed places (bathhouse banners, sumo hall, Chinatown, 王, 馬鹿, 和/中華, MEAT shop,
zodiac, 御用 lanterns) stay Japanese for now, and so does the face.bin kana input grid (needs an input decision).
3. See the stock-market ticker (Smith, area 5 S293-S300) and the minigame art (sumo, robo, lottery, market legend,
   name entry). Each minigame starts from a scene NPC; warp scene ids in `tools/debug/scenes.tsv`. Lottery: scene
   227 (area 4). Static route to a direct launcher not found (BOOT file table: minigame modules are entries 0x24..0x34,
   prx/bin pairs; loader 0x901bc via async queue 0x4e278).
-2. CLOSED 2026-11-30, not a translation bug: the mansion-exit ghost layer / stuck pinky-promise picture / missing
   actors at the altar (user reports 2026-11-27 and 11-30, Batocera and Mac PPSSPP 1.20.4) came from playing with
   PPSSPP fast-forward (Tab held) and VSync off. The user hit the same on the JP ISO; at normal speed the chain plays
   through. Headless replays never reproduced it (no fast-forward there). Their broken saves (`work/bato/`,
   `work/mac/`) store bad actor records (0x190e94+, stride 0x88) and load broken on JP too; warp re-entry fixes them.
   Reusable RE from the hunt: flags bit array 0x1932ec (test 0x1264c / set 0x126c0 / clear 0x1272c), inventory
   0x193a1c (u16 id, u16 count), sprite objects 0x1a9500 stride 0x70, rand = newlib (0xcdd4), scripts in
   `work/mac/` (savepoke, stepcmp, poke0).
-1. Open from session 7: (a) battle command bar seen in English in the mansion rat fight (`work/play/en1/0058.png`).
   (b) Staff roll and (c) title logo: done 2026-12-01 (below). (d) Item list, shop,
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
