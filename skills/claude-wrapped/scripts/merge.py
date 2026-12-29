#!/usr/bin/env python3
"""Merge the data.js of several machines into one Wrapped (numbers only, as before).

    python3 merge.py laptop/data.js desktop/data.js            # → ./claude-wrapped-merged/, opens the story
    python3 merge.py a/data.js b/data.js --out both --no-open

Each input is an aggregate written by wrapped.py / collect.py, so nothing private is read here either.
Counts are added up; streaks, range and busiest day are recomputed from the merged calendar; the longest
session is the longest on any one machine. tools / languages / models are top-N lists in data.js, so a name that
missed one machine's top list is undercounted there, and `projects` is a plain sum, so a repo worked on from
both machines counts twice.
"""
import collections
import datetime as dt
import json
import pathlib
import shutil
import sys
import webbrowser

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from collect import calendar_stats, write_data_js  # noqa: E402

TOP = {"tools": 8, "languages": 6, "models": 4}
SUMMED = ("sessions", "projects", "prompts", "hours_together")


def read_data_js(path):
    text = pathlib.Path(path).read_text().strip()
    prefix = "window.WRAPPED = "
    if not text.startswith(prefix):
        raise ValueError(f"{path}: not a Claude Wrapped data.js")
    return json.loads(text[len(prefix):].rstrip(";"))


def merge(parts):
    if not parts:
        raise ValueError("nothing to merge")
    calendar, tokens = collections.Counter(), collections.Counter()
    tops = {k: collections.Counter() for k in TOP}
    for p in parts:
        calendar.update(p.get("calendar") or {})
        tokens.update(p.get("tokens") or {})
        for k in TOP:
            tops[k].update(dict(p.get(k) or []))
    demo = any("demo" in str(p.get("generator", "")) for p in parts)
    return {
        "generator": "claude-wrapped (demo data)" if demo else "claude-wrapped",
        "generated": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "machines": len(parts),
        **calendar_stats(dict(calendar)),
        **{k: sum(p.get(k) or 0 for p in parts) for k in SUMMED},
        "longest_session_h": max(p.get("longest_session_h") or 0 for p in parts),
        "hours": [sum((p.get("hours") or [0] * 24)[h] for p in parts) for h in range(24)],
        "weekdays": [sum((p.get("weekdays") or [0] * 7)[i] for p in parts) for i in range(7)],
        **{k: tops[k].most_common(n) for k, n in TOP.items()},
        "tokens": dict(tokens), "calendar": dict(calendar),
    }


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Merge the data.js of several machines into one Wrapped.")
    ap.add_argument("inputs", nargs="+", help="data.js files (or the folders that hold them)")
    ap.add_argument("--out", default="claude-wrapped-merged", help="output folder")
    ap.add_argument("--no-open", action="store_true", help="don't open the browser")
    a = ap.parse_args(argv)
    paths = [pathlib.Path(i) / "data.js" if pathlib.Path(i).is_dir() else pathlib.Path(i) for i in a.inputs]
    try:
        data = merge([read_data_js(p) for p in paths])
    except (OSError, ValueError) as e:                # missing file, not a data.js, broken JSON
        sys.exit(f"merge.py: {e}")
    out = pathlib.Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy2(HERE.parent / "template" / "index.html", out / "index.html")
    write_data_js(data, out / "data.js")
    first, last = data["range"] or ("–", "–")
    print(f"{data['machines']} machines · {data['active_days']} active days ({first} → {last}) · "
          f"{data['hours_together']} h together · best streak {data['best_streak']} days\n→ {out / 'index.html'}")
    if not a.no_open:
        webbrowser.open((out / "index.html").as_uri())
    return out


if __name__ == "__main__":
    main()
