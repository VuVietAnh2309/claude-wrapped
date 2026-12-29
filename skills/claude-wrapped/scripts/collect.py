#!/usr/bin/env python3
"""Claude Wrapped — collector.

Reads Claude Code's local session logs (~/.claude/projects/*/*.jsonl) and returns aggregate numbers only:
counts per day / hour / weekday / tool / file type, focused time, streaks, tokens and models.

Privacy: no prompt or reply text, no file names or paths, no project names leave this function. File types
are taken from the extension of edited files only, and MCP tools are counted as one "MCP" label (their
names carry the user-chosen server name). Standard library only.
"""
import collections
import datetime as dt
import glob
import json
import os

LANG = {".py": "Python", ".ipynb": "Python", ".js": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript", ".jsx": "JavaScript",
        ".ts": "TypeScript", ".tsx": "TypeScript", ".html": "HTML", ".css": "CSS", ".scss": "CSS", ".md": "Markdown",
        ".mdx": "Markdown", ".json": "JSON", ".yml": "YAML", ".yaml": "YAML", ".toml": "TOML", ".sh": "Shell", ".zsh": "Shell",
        ".bash": "Shell", ".tex": "LaTeX", ".rs": "Rust", ".go": "Go", ".java": "Java", ".kt": "Kotlin", ".swift": "Swift",
        ".c": "C", ".h": "C", ".cpp": "C++", ".cc": "C++", ".hpp": "C++", ".cs": "C#", ".rb": "Ruby", ".php": "PHP",
        ".sql": "SQL", ".m": "MATLAB", ".r": "R", ".lua": "Lua", ".dart": "Dart", ".vue": "Vue", ".svelte": "Svelte"}
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
MCP = "MCP"              # mcp__<server>__<tool>: the server name is user-chosen (often a company or project), so drop it
GAP_S = 30 * 60          # events less than 30 min apart count as one focused stretch


def default_root():
    """Where Claude Code keeps transcripts: $CLAUDE_CONFIG_DIR/projects if that is set, else ~/.claude/projects."""
    cfg = os.environ.get("CLAUDE_CONFIG_DIR")
    return os.path.join(cfg, "projects") if cfg else "~/.claude/projects"


def collect(root=None, since=None, until=None):
    """Aggregate the session logs under root (default: default_root()). since / until are datetime.date bounds."""
    root = os.path.expanduser(root or default_root())
    days, hours, wdays, tools, langs, models = (collections.Counter() for _ in range(6))
    stamps, tokens, projects = collections.defaultdict(list), collections.Counter(), set()
    prompts = 0
    for path in glob.glob(os.path.join(root, "*", "*.jsonl")):
        with open(path, errors="ignore") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue                              # truncated / half-written line
                if not isinstance(r, dict):
                    continue                              # valid JSON but not a record, e.g. [1, 2]
                typ, ts = r.get("type"), r.get("timestamp")
                if typ not in ("user", "assistant") or not isinstance(ts, str):
                    continue
                try:
                    t = dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone()
                except ValueError:
                    continue
                if (since and t.date() < since) or (until and t.date() > until):
                    continue
                projects.add(os.path.dirname(path))
                days[t.date().isoformat()] += 1
                hours[t.hour] += 1
                wdays[t.weekday()] += 1
                if r.get("sessionId"):
                    stamps[r["sessionId"]].append(t)
                m = r.get("message") if isinstance(r.get("message"), dict) else {}
                if typ == "user" and isinstance(m.get("content"), str):
                    prompts += 1                                  # typed prompts (tool results are lists)
                if typ != "assistant":
                    continue
                if m.get("model") and not str(m["model"]).startswith("<"):
                    models[m["model"]] += 1
                for k, v in (m.get("usage") or {}).items():
                    if isinstance(v, (int, float)) and k.endswith("tokens"):
                        tokens[k] += v
                for c in m.get("content") or []:
                    if isinstance(c, dict) and c.get("type") == "tool_use":
                        name = c.get("name") or "?"
                        tools[MCP if name.startswith("mcp__") else name] += 1
                        p = (c.get("input") or {}).get("file_path") if c.get("name") in EDIT_TOOLS else None
                        if isinstance(p, str):
                            langs[LANG.get(os.path.splitext(p)[1].lower(), "Other")] += 1

    focused = longest = 0.0
    for ts_list in stamps.values():
        ts_list.sort()
        run = 0.0
        for a, b in zip(ts_list, ts_list[1:]):
            gap = (b - a).total_seconds()
            if gap <= GAP_S:
                run += gap
                focused += gap
            else:
                longest, run = max(longest, run), 0.0
        longest = max(longest, run)

    return {
        "generator": "claude-wrapped", "generated": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        **calendar_stats(days),
        "sessions": len(stamps), "projects": len(projects), "prompts": prompts,
        "hours_together": round(focused / 3600), "longest_session_h": round(longest / 3600, 1),
        "hours": [hours[h] for h in range(24)], "weekdays": [wdays[i] for i in range(7)],
        "tools": tools.most_common(8), "languages": langs.most_common(6), "models": models.most_common(4),
        "tokens": {k: int(v) for k, v in tokens.items()}, "calendar": dict(days),
    }


def calendar_stats(days):
    """range, active_days, best_streak, busiest_day from {iso date: events}."""
    d = sorted(days)
    best = streak = 0
    prev = None
    for s in d:
        cur = dt.date.fromisoformat(s)
        streak = streak + 1 if prev and (cur - prev).days == 1 else 1
        best, prev = max(best, streak), cur
    busiest = max(days.items(), key=lambda kv: kv[1]) if days else (None, 0)
    return {"range": [d[0], d[-1]] if d else None, "active_days": len(d), "best_streak": best,
            "busiest_day": {"date": busiest[0], "events": busiest[1]}}


def write_data_js(data, path):
    """The page reads window.WRAPPED from data.js (works from file:// without a server)."""
    with open(path, "w") as fh:
        fh.write("window.WRAPPED = " + json.dumps(data) + ";\n")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Aggregate Claude Code session logs (numbers only).")
    ap.add_argument("--projects-dir", "--root", dest="root", default=None,
                    help="transcripts folder (default: $CLAUDE_CONFIG_DIR/projects, else ~/.claude/projects)")
    ap.add_argument("--year", type=int, help="only this calendar year")
    ap.add_argument("--json", action="store_true", help="print the aggregate as JSON")
    a = ap.parse_args()
    s = u = None
    if a.year:
        s, u = dt.date(a.year, 1, 1), dt.date(a.year, 12, 31)
    out = collect(a.root, s, u)
    print(json.dumps(out, indent=1) if a.json else {k: out[k] for k in ("range", "active_days", "hours_together", "best_streak")})
