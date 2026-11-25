# Skill gotchas (one line each: reference file, then the fact)

- scripts/psp.py: a WebSocket close frame (op 8, PPSSPP exited/crashed) was parsed as JSON and surfaced as "utf-8 codec can't decode" or "Expecting value"; now raises EOFError with a clear message. Debugger frames are also decoded with errors='replace' (game log text is raw Shift-JIS). Fixed in the local skill copy 2026-11-25.
- references/platform-psp.md: this game's UMD has a plain-ELF `PSP_GAME/SYSDIR/BOOT.BIN` beside the encrypted EBOOT; it is the program to patch (no PPSSPP dump needed), and PPSSPPHeadless ignores DumpFileTypes in the memstick ini.
- references/emulator-qa.md: play.py PSP shots are stored at 2x (960x544), so sheet.py --crop on them takes 2x coordinates; emu.py shots are 480x272.
