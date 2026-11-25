# Skill gotchas (one line each: reference file, then the fact)

- scripts/psp.py: a WebSocket close frame (op 8, PPSSPP exited/crashed) was parsed as JSON and surfaced as "utf-8 codec can't decode" or "Expecting value"; now raises EOFError with a clear message. Debugger frames are also decoded with errors='replace' (game log text is raw Shift-JIS). Fixed in the local skill copy 2026-11-25.
- references/platform-psp.md: this game's UMD has a plain-ELF `PSP_GAME/SYSDIR/BOOT.BIN` beside the encrypted EBOOT; it is the program to patch (no PPSSPP dump needed), and PPSSPPHeadless ignores DumpFileTypes in the memstick ini.
- references/emulator-qa.md: play.py PSP shots are stored at 2x (960x544), so sheet.py --crop on them takes 2x coordinates; emu.py shots are 480x272.
- references/emulator-qa.md (PPSSPP): ws.call('cpu.resume') never returns (the reply has no ticket, psp.WS.call waits forever); send it raw and wait for cpu.stepping, as tools/memwatch.py does. memory.breakpoint.add {address,size,read,write,enabled} works for read watches.
- references/platform-psp.md: some games open data files by an (LBA, size) table inside the EBOOT, not via the ISO directory; iso9660.patch moving a grown file to the image end then crashes the game at load until that table is re-pointed (this game: BOOT.BIN ~0x115600).
