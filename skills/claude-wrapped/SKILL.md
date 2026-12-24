---
name: claude-wrapped
description: Build the user's "Wrapped" year-in-review for Claude Code — hours together, streaks, peak hour, top tools, languages, tokens and an agent personality — as an animated story page plus a 9:16 story image and MP4 to post on Instagram / Facebook. Use when the user asks for their Claude Code wrapped, year in review, usage story, stats to share, or "show my wrapped".
---

# Claude Wrapped

Turns the local Claude Code session logs (`~/.claude/projects/*/*.jsonl`, or `$CLAUDE_CONFIG_DIR/projects`) into a 9-slide story (one HTML page, no
build, three.js via CDN) and, optionally, a 1080×1920 MP4 and story PNG.

## Workflow

Paths are relative to this skill's folder (`${CLAUDE_PLUGIN_ROOT}/skills/claude-wrapped` as a plugin,
`~/.claude/skills/claude-wrapped` when copied by hand). Never write into the skill folder.

1. **Generate** – `python3 <skill>/scripts/wrapped.py --out ./claude-wrapped` (this calendar year; `--all` for every
   session still on disk, `--year 2025` for another year, `--demo` / `--demo month` for fake data). With under ~45 days
   on disk the story titles itself "Your month" — that is expected, not an error. Transcripts are read from
   `$CLAUDE_CONFIG_DIR/projects` when that is set, else `~/.claude/projects`; `--projects-dir <folder>` overrides both
   (use it when the user keeps Claude Code's data elsewhere). If none are found it says which folder it tried. It copies `template/index.html`,
   writes `data.js` (aggregate numbers only) and opens the page. Tell the user the headline numbers it prints.
2. **Video / story image** (if asked to share or post) – `python3 <skill>/scripts/wrapped.py --out ./claude-wrapped --video --no-open`.
   Needs `pip install playwright` (it reuses the installed Chrome) and `ffmpeg`. Writes `claude-wrapped.mp4`
   (≈34 s, under Instagram's 60 s story limit) and `claude-wrapped-story.png`. Without them, point the user to the
   page's last slide: 📱 Story image, 🎬 Record story video (Chrome asks to share the tab once).
3. **Several machines** (if the user works on more than one) – run step 1 on each and copy the other machine's
   `claude-wrapped/` folder over (AirDrop, `scp`, a USB stick; `data.js` holds numbers only), then
   `python3 <skill>/scripts/merge.py laptop/claude-wrapped desktop/claude-wrapped`. Inputs can be `data.js` files or
   the folders that hold them; output goes to `./claude-wrapped-merged/` (`--out` to change, `--no-open` to skip the
   browser). It reads only the aggregates; streaks, range and busiest day are recomputed, `projects` is a plain sum (a
   repo on both counts twice). A missing or non-Wrapped input stops with a one-line `merge.py: …` message and writes
   nothing; relay it (usually a wrong path, or the folder was copied before step 1 finished).
4. **Getting it to the phone** – AirDrop the MP4, or on macOS import it into Photos
   (`osascript -e 'tell application "Photos" to import {POSIX file "<abs path>"}'`) so iCloud Photos syncs it.
   Suggest adding music inside Instagram / Facebook rather than baking a song into the file (copyright).

## Rules

- **Privacy:** `collect.py` must keep returning numbers only — never prompt/reply text, file names, paths or
  project names. File types come from extensions. Don't upload `data.js` anywhere unless the user asks.
- If few days are found, mention Claude Code's `cleanupPeriodDays` setting (old transcripts are deleted; default 30
  days) and how to raise it in `~/.claude/settings.json`. The page's last slide shows the same tip for real data
  under ~300 days (never for demo data, and hidden in exported images and video).
- `--video` stops before recording, with a one-line message, when playwright is missing or ffmpeg is missing or
  broken (`brew reinstall ffmpeg`). Relay that message; the page's 📱 / 🎬 buttons still work without either.
- Unofficial project: don't present it as an Anthropic product or use Anthropic logos.
- Data shape: [references/data.md](references/data.md). Persona rules live in `template/index.html` (search `persona`).
