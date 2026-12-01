# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-11-25 | Base | edit the Google Translate ISO's text; fresh translation from Japanese | Fresh translation from the Japanese ISO (the machine patch "Engrish Gugule" only shows where text lives; its wording, e.g. 雷神 "Rizing", is not reused). |
| D2 | 2026-11-25 | Honorifics | drop; keep | **Drop** (same as Ziria): no -san/-sama/-dono; Mr./Master/Lord where the tone needs it. |
| D3 | 2026-11-25 | Romanization | Hepburn + English; fan-wiki names | **Hepburn + English**: Japanese names in Hepburn (Raijin, Yuriwaka), katakana English names as English (Red Bear, Scar Wolf), ドル = dollars, ジパング = Jipang. |
| D4 | 2026-11-25 | Scope | everything; story + system only | **Everything**: story (area_XX.bin), BOOT.BIN items/skills/battle/menus, minigames, graphics text (location cards etc.). Credits: not asked yet, default leave as is. |
| D5 | 2026-11-25 | Font | keep the game's fixed-width ASCII font; add a VWF | **Add a VWF** (MIPS patch in the ELF, re-signed EBOOT). |
| D6 | 2026-11-25 | Specs and plans | need approval; pre-approved | Not asked; treated as pre-approved ("let's go for the final stretch"), report at phase ends. |
| D7 | 2026-11-27 | Title logo (onmem 01_14, 03_05) | redraw in English; keep | **Keep the Japanese logo** (it already carries "The Apocalypse IV"). 2026-12-01, user: subtitle it: "Far East of Eden" beside 天外魔境 (01_14 only; 03_05 has no room). |
| D8 | 2026-12-01 | Staff roll | keep Japanese; translate | **Translate** (user): roles in English, names romanized in Western order (`tools/staffroll.py`). |
