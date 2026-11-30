# Changelog

## v0.1.0 — unreleased

First version.

- `scripts/wrapped.py`: one command — reads `~/.claude/projects`, writes aggregate-only `data.js`, opens a 9-slide
  story (`--year`, `--all`, `--demo`, `--video`).
- Slides: time together + calendar heatmap, 3D 24-hour towers, toolbelt race, languages donut, tokens, wildest day,
  agent personality (Night-Owl / Early-Bird / Weekend / Daylight × Terminal Warrior / Craftsperson / Researcher /
  Conductor / Explorer), share card.
- Exports: 1080×1920 story PNG and card PNG from the page; MP4 either from the page (Chrome tab capture) or
  headless with `--video` (Playwright + ffmpeg, no prompt).
- Claude Code plugin + skill (`/plugin install claude-wrapped@claude-wrapped`).
