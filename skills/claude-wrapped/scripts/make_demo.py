#!/usr/bin/env python3
"""Fake but plausible Wrapped data, for screenshots and for trying the page without any logs.

    demo(2026)                 # a full year (Jan 6 – Dec 20)
    demo(2026, span="month")   # the last 30 days only — what most people have, since Claude Code keeps 30 days of logs
"""
import datetime as dt
import json
import random

SPANS = ("year", "month")


def demo(year=None, seed=7, span="year"):
    if span not in SPANS:
        raise ValueError(f"span must be one of {SPANS}")
    rnd = random.Random(seed)
    year = year or dt.date.today().year
    end = dt.date(year, 12, 20)
    start = dt.date(year, 1, 6) if span == "year" else end - dt.timedelta(days=29)
    k = 1.0 if span == "year" else 0.1          # a month is roughly a tenth of the totals
    cal, d = {}, start
    while d <= end:
        weekday_bias = 0.55 if d.weekday() >= 5 else 0.85
        if span == "month":
            weekday_bias += 0.1
        if rnd.random() < weekday_bias:
            cal[d.isoformat()] = int(rnd.lognormvariate(5.6, 0.8))
        d += dt.timedelta(days=1)
    busiest = max(cal.items(), key=lambda kv: kv[1])
    hours = [int((40 + 900 * max(0, 1 - abs(h - 15) / 6) + 1300 * max(0, 1 - abs(h - 22) / 3) + rnd.randint(0, 120)) * k)
             for h in range(24)]
    s = lambda n: int(n * k)                     # noqa: E731
    return {
        "generator": "claude-wrapped (demo data)", "generated": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "range": [min(cal), max(cal)], "active_days": len(cal), "best_streak": 23 if span == "year" else 9,
        "sessions": s(412), "projects": 17 if span == "year" else 6, "prompts": s(6240),
        "hours_together": s(486), "longest_session_h": 6.2 if span == "year" else 4.8,
        "busiest_day": {"date": busiest[0], "events": busiest[1]},
        "hours": hours, "weekdays": [s(n) for n in (5400, 5900, 6100, 5800, 4900, 2300, 2100)],
        "tools": [[t, s(n)] for t, n in (("Bash", 18240), ("Read", 9310), ("Edit", 7420), ("Grep", 3110), ("Write", 1880),
                                         ("WebSearch", 640))],
        "languages": [[l, s(n)] for l, n in (("TypeScript", 3120), ("Python", 2410), ("Markdown", 980), ("CSS", 610),
                                             ("Shell", 420), ("Other", 230))],
        "models": [["claude-opus", s(52000)], ["claude-sonnet", s(21000)]],
        "tokens": {"output_tokens": s(48_600_000), "cache_read_input_tokens": s(9_800_000_000), "input_tokens": s(410_000),
                   "cache_creation_input_tokens": s(260_000_000)},
        "calendar": cal,
    }


if __name__ == "__main__":
    print(json.dumps(demo(), indent=1)[:400], "...")
