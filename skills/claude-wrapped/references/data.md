# data.js

`window.WRAPPED = { ... }` written by `scripts/collect.py` (or `make_demo.py`). All fields are aggregates.

| Field | Meaning |
|---|---|
| `generator` | `"claude-wrapped"`, or `"claude-wrapped (demo data)"` — the page shows the demo ribbon and hides the `cleanupPeriodDays` tip for demo data |
| `generated` | ISO timestamp of the run (local time) |
| `range` | `[first, last]` ISO dates with any activity. The page derives the period from its length: ≤ 45 days "month", < 300 days "N months", otherwise "year" |
| `active_days`, `best_streak` | days with activity; longest run of consecutive active days |
| `hours_together` | focused time: gaps ≤ 30 min between consecutive events in a session are summed |
| `longest_session_h` | longest such uninterrupted stretch, hours |
| `sessions`, `projects`, `prompts` | session count, project-folder count, typed prompts (tool results excluded) |
| `busiest_day` | `{date, events}` — day with most user + assistant messages |
| `hours[24]`, `weekdays[7]` | event counts per local hour / weekday (Mon = 0) |
| `tools` | `[[name, calls], …]` top 8 tool calls; every MCP tool (`mcp__<server>__<tool>`) is counted as `MCP`, so server names never appear |
| `languages` | `[[language, edits], …]` from extensions of files touched by Edit / Write / MultiEdit / NotebookEdit |
| `models` | `[[model, assistant messages], …]` |
| `tokens` | summed `usage` fields (`output_tokens`, `cache_read_input_tokens`, …) |
| `calendar` | `{date: events}` for the heatmap |
| `machines` | only in output of `merge.py`: how many data.js files were combined |

`merge.py` sums the counts (`sessions`, `projects`, `prompts`, `hours_together`, `hours`, `weekdays`, `tokens`,
`calendar`, and the top-N `tools` / `languages` / `models` lists), takes the max `longest_session_h`, and recomputes
`range`, `active_days`, `best_streak` and `busiest_day` from the merged calendar. A demo input keeps the demo
`generator`.
