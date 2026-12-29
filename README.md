<h1 align="center">🎁 Claude Wrapped</h1>

<p align="center"><b>Your year (or month) with Claude Code, as a story you can post.</b><br>
Hours together, streaks, peak hour, your toolbelt, languages, tokens and an agent personality —
built from the session logs already on your machine, exported as a 9:16 image and an MP4 for Instagram / Facebook stories.</p>

<p align="center"><b>English</b> · <a href="README.vi.md">Tiếng Việt</a></p>

<p align="center">
  <a href="https://vuvietanh2309.github.io/claude-wrapped/"><img src="https://img.shields.io/badge/live%20demo-open-f3c969" alt="Live demo"></a>
  <a href="https://github.com/VuVietAnh2309/claude-wrapped/actions/workflows/test.yml"><img src="https://github.com/VuVietAnh2309/claude-wrapped/actions/workflows/test.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/Claude%20Code-plugin-d97757" alt="Claude Code plugin">
  <img src="https://img.shields.io/badge/python-stdlib%20only-3776AB?logo=python&logoColor=white" alt="stdlib only">
  <img src="https://img.shields.io/badge/data-stays%20local-2ea043" alt="local only">
  <img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT">
</p>

<p align="center">
  <img src="assets/demo.gif" alt="Animated story: hours together, 3D peak-hour towers, toolbelt, languages, tokens, personality, share card" width="300">
  &nbsp;&nbsp;
  <img src="assets/story-demo.png" alt="Exported 9:16 story image" width="300">
</p>
<p align="center"><sub>Demo data. Left: the story (≈34 s). Right: the exported 1080×1920 story image.</sub></p>

<p align="center"><b>▶ Try it in your browser, nothing to install:</b>
<a href="https://vuvietanh2309.github.io/claude-wrapped/">a year</a> ·
<a href="https://vuvietanh2309.github.io/claude-wrapped/month/">a month</a> (demo data)</p>

## Quick start

**As a Claude Code plugin:**

```
/plugin marketplace add VuVietAnh2309/claude-wrapped
/plugin install claude-wrapped@claude-wrapped
```

Then ask Claude: *"show my wrapped"* — or *"make my wrapped video for Instagram"*.

**Or by hand** (Python 3.10+, nothing to install):

```bash
git clone https://github.com/VuVietAnh2309/claude-wrapped
python3 claude-wrapped/skills/claude-wrapped/scripts/wrapped.py          # this year → ./claude-wrapped/, opens the story
python3 claude-wrapped/skills/claude-wrapped/scripts/wrapped.py --demo   # fake data, nothing read (--demo month: 30 days)
```

Running it in early January for the year that just ended? Add `--year 2026`. Without it, Wrapped takes the current
calendar year, which so far has only a few days (it prints a reminder when that happens).

Click / tap the right or left half (or ← →) to move, Space to pause. On the last slide:
**📱 Story image (9:16)** · **🎬 Record story video** (Chrome asks once to share the tab) · **Card only**.

## Post it

```bash
pip install playwright        # reuses your installed Chrome
python3 claude-wrapped/skills/claude-wrapped/scripts/wrapped.py --video   # + ffmpeg
```

writes `claude-wrapped.mp4` (1080×1920, ≈34 s — under the 60 s story limit) and `claude-wrapped-story.png`.
AirDrop them to your phone (or import into Photos and let iCloud sync), then *Create story* and add music from the
app's own library.

<details>
<summary><b>🔒 What it reads, what it keeps</b></summary>

<br>

- Reads Claude Code's local transcripts in `~/.claude/projects/*/*.jsonl` (or `$CLAUDE_CONFIG_DIR/projects` when that
  is set; `--projects-dir` points anywhere else). Nothing is uploaded; the page is a local
  file (fonts and three.js come from public CDNs).
- Keeps **numbers only** in `data.js`: counts per day / hour / weekday / tool, focused time, streaks, tokens, models.
- Never stores prompt or reply text, file names, paths or project names. Languages come from the **extension** of
  edited files.
- The share image shows the same aggregate numbers and nothing else.

</details>

<details>
<summary><b>📊 How the numbers are made</b></summary>

<br>

| Slide | Number |
|---|---|
| Time together | sum of gaps ≤ 30 min between consecutive events in a session (idle time is not counted) |
| Streak | longest run of consecutive days with any activity |
| Peak hour | local hour with the most messages and tool calls |
| Toolbelt | `tool_use` blocks by tool name |
| What you built | Edit / Write / MultiEdit / NotebookEdit calls by file extension |
| Words on the page | summed `output_tokens` (≈ 0.75 words per token, 90 k words per novel) and `cache_read_input_tokens` |
| Wildest day | day with the most user + assistant messages |
| Personality | when you work (after 8 pm, before 10 am, weekends) × how (shell, edits, reading, sub-agents) |

Field list: [references/data.md](skills/claude-wrapped/references/data.md).
</details>

<details>
<summary><b>⚠️ Only part of your year?</b></summary>

<br>

Claude Code deletes old transcripts after `cleanupPeriodDays` (30 days by default), so most people have about a month
on disk. The story adapts: under ~45 days it becomes **"Your month with an AI pair programmer"** with a bigger calendar,
a few months becomes "Your 3 months", and the share card shows the date range instead of the year. Raise the setting so
next year's Wrapped is complete (the last slide also shows this tip when your history is short):

<p align="center">
  <img src="assets/month-open-demo.png" alt="Month mode: opening slide reads 'Your month with an AI pair programmer'" width="260">
  &nbsp;
  <img src="assets/story-month-demo.png" alt="Month mode: exported story image with the date range instead of the year" width="260">
</p>
<p align="center"><sub>Month mode, from <code>--demo month</code> (demo data).</sub></p>


```json
// ~/.claude/settings.json
{ "cleanupPeriodDays": 400 }
```

`--all` uses every session still on disk; `--year 2025` picks another year.

Two machines? Run Wrapped on each, copy one `data.js` over, then
`python3 claude-wrapped/skills/claude-wrapped/scripts/merge.py laptop/data.js desktop/data.js` builds one story
(numbers only; streaks are recomputed across both, and a day on both machines counts once. `projects` is a plain sum,
so a repo opened on both machines counts twice). Folders that hold a `data.js` work too; the story goes to
`./claude-wrapped-merged/` (`--out` to change it, `--no-open` to skip the browser).
</details>

<details>
<summary><b>📁 Repo layout</b></summary>

<br>

```
.claude-plugin/              plugin.json + marketplace.json
skills/claude-wrapped/
  SKILL.md                   skill entry point for Claude Code
  scripts/wrapped.py         one command: collect → page → (video)
  scripts/collect.py         log aggregation (stdlib only)
  scripts/render_video.py    headless MP4 + story PNG (Playwright + ffmpeg)
  scripts/merge.py           combine the data.js of several machines
  scripts/make_demo.py       fake data
  template/index.html        the story (three.js via CDN, no build)
  references/data.md         data.js fields
tests/                       pytest on synthetic transcripts (incl. the numbers-only privacy check)
.github/workflows/           tests · demo site (GitHub Pages, demo data only)
assets/                      README media (demo data)
```
</details>

## Roadmap

Small things planned for this Wrapped season. Ideas and pull requests are welcome.

- [x] **Merge several machines.** Combine the aggregate `data.js` of a laptop and a desktop into one story (numbers
      only, as today): `scripts/merge.py laptop/data.js desktop/data.js` (v0.4).
- [x] **Vietnamese README** ([README.vi.md](README.vi.md)) and transcripts outside `~/.claude`
      (`CLAUDE_CONFIG_DIR`, `--projects-dir`) (v0.4).
- [ ] **Projects counted once across machines.** `merge.py` sums `projects`; a salted hash per project folder in
      `data.js` (never the name) would let it count a repo opened on two machines once.
- [ ] **Square card.** A 1080×1080 export next to the 9:16 story, for feeds that crop tall images.
- [ ] **Year over year.** When two years are on disk, show the change ("+40 % focused hours") on the closing card.
- [ ] **Translated slides.** Slide text in a separate strings file, starting with Vietnamese.

## Disclaimer

Unofficial community project — not affiliated with or endorsed by Anthropic. "Claude" and "Claude Code" are
trademarks of Anthropic.

## License

MIT © Vu Viet Anh
