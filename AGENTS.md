# Tengai Makyou: Daiyon no Mokushiroku - The Apocalypse IV (PSP) English translation

Skill: translate-retro-game at `~/.claude/skills/translate-retro-game` (`$SKILL`; env `TRANSLATE_SKILL` and
`PPSSPP_HEADLESS` set in the untracked `.claude/settings.local.json`). Read its SKILL.md before ROM, text or QA work.

## Commands (run from repo root)
- Build:    `python3 -X utf8 tools/build.py [--markers[=N]]` -> `build/tengai4_en.iso` (checks `rom.sha1` first)
- Extract:  `python3 -X utf8 tools/script.py extract` -> `script/area_XX.csv` (keeps existing `en` cells)
- Translate: `tools/batches.py split --only 'area_02:'` -> `work/tl/bNNN.tsv`; `batches.py reuse bNNN` (same-JP lines
  from earlier batches -> out.tsv, prints the rest); write the rest in `bNNN.add.tsv`; `batches.py check|merge
  bNNN` (wraps to 352 px, fills S twins). Terms: `tools/terms.py`. Glossary `glossary.md` is binding.
- Check:    `python3 -X utf8 tools/check.py` (rom hash + unittest; pre-commit hook via `git config core.hooksPath tools/hooks`)
- Smoke:    `python3 -X utf8 $SKILL/scripts/emu.py build/tengai4_en.iso --out work/qa/smoke --route tools/routes/newgame.txt --smoke`
- Warp:     `python3 -X utf8 tools/debug/warp.py --make-base` once per build, then `tools/debug/warp.py SCENE
  [--iso ISO --base STATE --state-out F]` (scene ids in `tools/debug/scenes.tsv`; player control: see status)
- Emulator: `tools/ppsspp-headless/PPSSPPHeadless` (copied from tengai-makyou-collection-psp's build; env
  `PPSSPP_HEADLESS`). Bash calls outside Claude need `PPSSPP_HEADLESS=$PWD/tools/ppsspp-headless/PPSSPPHeadless`.

## Paths
- `rom/tengai4_jp.iso` (symlink to the Caravan JPN dump, sha1 in `rom.sha1`), `rom/tengai4_mt.iso` (Google-
  Translate ISO, reference only, never a base). Extracted files: `work/jp/`, `work/en/` (gitignored).
- Format notes: `docs/re/README.md`. Rulings: `docs/decisions.md`. Glossary: `glossary.md`. State: `docs/status.md`.
- Tools: `tools/arc.py` (archives + BOOT.BIN TOCs), `tools/evsec.py` (event dialogue sections),
  `tools/textsec.py` (section 0 string tables), `tools/prxtext.py` + `prxcheck.py` (area module text, M ids), `tools/toc_scan.py` (finds TOCs), `tools/memwatch.py` (who reads a
  RAM byte or runs a PC, from a PPSSPP state), `tools/peek.py` (RAM dump), `tools/marker_exp.py`, `tools/vwf.py`
  (VWF code + font patch), `tools/mips.py` (assembler), `tools/relocs.py` (PRX relocs; patches must not touch them). MIPS: `.venv/bin/python` has capstone (docs/re §Engine).

## Rulings
- Edit source files only with the file-edit tool (the guard hook blocks sed -i and heredoc writes).
- Fresh translation from Japanese; the machine-translated ISO is a map of changed files only (D1).
- Honorifics dropped; Hepburn + English names; dollars; Jipang; everything in scope; VWF (D2-D5).
- Keep the count of 0xFF timing marks in every event message (voice/typing timing lists depend on it).
- Commit as second-save (repo-local git config); publish under the second-save org, only on the user's go.
- Subagents: `translate-retro-game:<type>` agent types (translator, reviewer, visual-qa, playtester, graphics).

## Status
`docs/status.md`: done, next, open bugs. Update it at the end of every session.
