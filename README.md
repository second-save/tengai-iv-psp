# Tengai Makyou: Daiyon no Mokushiroku - The Apocalypse IV (PSP) English translation

**v1.0.3 (2026-12-06).** Unofficial English fan translation of **Tengai Makyou: Daiyon no Mokushiroku - The Apocalypse
IV** (PSP, Hudson Soft / Red Company, 2006): the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

![Candy's dialogue](docs/screenshots/4_dialogue.gif)

| Title | Dialogue | Battle |
|---|---|---|
| ![Title screen](docs/screenshots/1_title.png) | ![Dialogue](docs/screenshots/2_dialogue.png) | ![Battle](docs/screenshots/3_battle.png) |

## Translation status

| Part | Status |
|---|---|
| Dialogue and story (all 14 areas, events and town talk) | Translated, fresh from the Japanese |
| Menus, items, spells, arts, enemies, battle and system messages, save screen | Translated |
| Menu and battle graphics, signs, chapter captions, minigame art | Redrawn in English; some props in Japanese-themed places (bathhouse, sumo hall, Chinatown banners) stay Japanese |
| Title screen | Original logo kept (it already reads "Far East of Eden / The Apocalypse IV") |
| Name entry | Japanese kana grid |
| Voices (anime movies, art cut-ins, voice-only battle lines, songs) | English subtitles added (the original has none) |
| Staff roll, opening credits, ending legend | Translated; text burnt into the movies is covered by English boxes |

Known issues: subtitles were timed and transcribed with speech recognition and checked by context, so a few lines may
be slightly off. Saves made with the Japanese game or an older build show Japanese in the PSP save dialog until saved
again. Tested in PPSSPP (Mac, Windows, Android, iPhone); not yet on a real PSP or Vita. On iPhone, Manic Emu went black at some movies (they play
fine in PPSSPP): use the official PPSSPP app. See [Issues](../../issues).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, VWF, graphics, subtitles, build. |
| `tests/` | Test suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md` | Rulings with their reasons; current progress and open bugs. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ISO

Needs Python 3.12+, Pillow, a C compiler (for sign_np) and your own dump of the Japanese game.

```sh
git clone https://github.com/second-save/tengai-iv-psp
cd tengai-iv-psp
# copy your dump to: rom/tengai4_jp.iso
#   (1,319,403,520 bytes, SHA-1 c2b88df62da4df3c5c507fbfd5235493801ce577; the build refuses any other dump, see rom.sha1)
bash tools/build_sign_np.sh                            # builds sign_np, which signs EBOOT.BIN for a PSP / Vita
python -X utf8 tools/build.py                          # -> build/tengai4_en.iso
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/second_save)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Hudson Soft's and Red Company's and is
included only so the translation can be checked against it. Tengai Makyou: Daiyon no Mokushiroku is (c) Hudson Soft /
Red Company (now Konami); this project is not affiliated with them. Do not share patched ISOs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
