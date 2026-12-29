# Changelog

## Unreleased

- `merge.py`: a missing file or a file that is not a Wrapped `data.js` now ends with a one-line `merge.py: …` error
  instead of a traceback, and nothing is written.
- Tests: `merge.py` edge cases (nothing to merge, older or sparse `data.js`, top lists summed across machines,
  longest session) and the CLI (folders as input, no active days, bad input).
- READMEs: `merge.py` takes folders, writes to `./claude-wrapped-merged/`, and has `--out` / `--no-open`.
- Privacy fix: MCP tools are logged as `mcp__<server>__<tool>`, and the server name (user-chosen, often a company or
  project) reached `data.js`, the tool race and the share card when such a tool made the top 8. `collect.py` now
  counts every MCP call as `MCP`. ([#21](https://github.com/VuVietAnh2309/claude-wrapped/issues/21))
- Early January: with no `--year`, `wrapped.py` points at the year that just ended (`try --year 2026 or --all` when
  the new year has no sessions yet, a one-line reminder when it has a few). READMEs say to add `--year 2026`.
- Tests: a session across New Year's Eve in UTC+7 splits by local year (calendar, hours, longest session, CLI);
  `merge.py` drops unknown keys and writes only numbers, ISO dates and `[label, count]` pairs.

## v0.4.0 — 2026-12-14

- Fix: a transcript line that is valid JSON but not a record (e.g. `[1, 2]`), or a record whose `timestamp` is not
  a string, crashed `collect.py`; such lines are now skipped like truncated ones. ([#8](https://github.com/VuVietAnh2309/claude-wrapped/issues/8))
- Transcripts are found under `$CLAUDE_CONFIG_DIR/projects` when `CLAUDE_CONFIG_DIR` is set; `--projects-dir` (alias of
  `--root`) points `wrapped.py` / `collect.py` at any other folder.
- `README.vi.md`: Vietnamese quick start, sharing steps and privacy notes; the English README links to it.
- `scripts/merge.py` combines the `data.js` of several machines into one story (roadmap item). Counts are summed;
  range, active days, best streak and busiest day are recomputed from the merged calendar. `collect.py` exposes the
  shared `calendar_stats()` helper.

## v0.3.0 — 2026-12-11

- The last slide shows the `cleanupPeriodDays` tip when less than ~300 days are on disk (real data only; hidden in
  exported images and video), so people who open the page without reading the terminal still see it.
- README: month-mode screenshots (opening slide and story image, demo data) and a short roadmap.
- Tests: `--demo month` covers a 30-day range and the page has the tip wiring.
- Fix: `--video` with a broken ffmpeg (e.g. after a Homebrew upgrade removed a library it links to) recorded the
  whole story and then ended in a traceback; a missing playwright did too. It now checks both before recording and
  prints a one-line fix, and an encoding failure keeps the story image. ([#6](https://github.com/VuVietAnh2309/claude-wrapped/issues/6))
- `references/data.md` documents `generator` / `generated` and how the page picks month / months / year.

## v0.2.0 — 2026-12-01

- **Live demo** on GitHub Pages, rebuilt from the template on every change with demo data only:
  [a year](https://vuvietanh2309.github.io/claude-wrapped/) · [a month](https://vuvietanh2309.github.io/claude-wrapped/month/).
  Demo stories carry a small "demo data · make yours" link (hidden in exported images and video).
- **Month mode.** Claude Code keeps ~30 days of transcripts by default, so a short history no longer calls itself
  "your year": under ~45 days the story says "Your month", a few months say "Your N months", the card and story image
  show the date range, and the calendar uses bigger cells. `wrapped.py` prints the `cleanupPeriodDays` fix whenever
  less than ~300 days are on disk.
- `--demo month` for a 30-day demo.
- Page metadata (description, Open Graph preview, favicon) so shared demo links show a preview.
- Fix: the story PNG written by `--video` had scattered, cut-off text (html2canvas mis-handles the 2.5× zoom of the
  headless export page); images are now snapshotted at zoom 1. The page's own buttons were not affected.
- Fix: the wildest-day date and calendar could shift by one day for users west of UTC (dates were parsed as UTC
  midnight and shown in local time).
- Tests (pytest, synthetic transcripts only) covering counts, focused-time gaps, streaks, tokens, date windows, the CLI
  and the numbers-only privacy promise; CI on Python 3.10 / 3.12 / 3.13 and macOS. Minimum Python is now 3.10
  (3.9 is end-of-life and no longer available on CI runners).

## v0.1.0 — 2026-11-30

First version.

- `scripts/wrapped.py`: one command — reads `~/.claude/projects`, writes aggregate-only `data.js`, opens a 9-slide
  story (`--year`, `--all`, `--demo`, `--video`).
- Slides: time together + calendar heatmap, 3D 24-hour towers, toolbelt race, languages donut, tokens, wildest day,
  agent personality (Night-Owl / Early-Bird / Weekend / Daylight × Terminal Warrior / Craftsperson / Researcher /
  Conductor / Explorer), share card.
- Exports: 1080×1920 story PNG and card PNG from the page; MP4 either from the page (Chrome tab capture) or
  headless with `--video` (Playwright + ffmpeg, no prompt).
- Claude Code plugin + skill (`/plugin install claude-wrapped@claude-wrapped`).
