#!/usr/bin/env python3
"""Fake but plausible Wrapped data, for screenshots and for trying the page without any logs."""
import datetime as dt
import json
import random


def demo(year=None, seed=7):
    rnd = random.Random(seed)
    year = year or dt.date.today().year
    start, end = dt.date(year, 1, 6), dt.date(year, 12, 20)
    cal, d = {}, start
    while d <= end:
        weekday_bias = 0.55 if d.weekday() >= 5 else 0.85
        if rnd.random() < weekday_bias:
            cal[d.isoformat()] = int(rnd.lognormvariate(5.6, 0.8))
        d += dt.timedelta(days=1)
    busiest = max(cal.items(), key=lambda kv: kv[1])
    hours = [int(40 + 900 * max(0, 1 - abs(h - 15) / 6) + 1300 * max(0, 1 - abs(h - 22) / 3) + rnd.randint(0, 120)) for h in range(24)]
    return {
        "generator": "claude-wrapped (demo data)", "generated": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "range": [min(cal), max(cal)], "active_days": len(cal), "best_streak": 23, "sessions": 412, "projects": 17,
        "prompts": 6240, "hours_together": 486, "longest_session_h": 6.2,
        "busiest_day": {"date": busiest[0], "events": busiest[1]},
        "hours": hours, "weekdays": [5400, 5900, 6100, 5800, 4900, 2300, 2100],
        "tools": [["Bash", 18240], ["Read", 9310], ["Edit", 7420], ["Grep", 3110], ["Write", 1880], ["WebSearch", 640]],
        "languages": [["TypeScript", 3120], ["Python", 2410], ["Markdown", 980], ["CSS", 610], ["Shell", 420], ["Other", 230]],
        "models": [["claude-opus", 52000], ["claude-sonnet", 21000]],
        "tokens": {"output_tokens": 48_600_000, "cache_read_input_tokens": 9_800_000_000, "input_tokens": 410_000,
                   "cache_creation_input_tokens": 260_000_000},
        "calendar": cal,
    }


if __name__ == "__main__":
    print(json.dumps(demo(), indent=1)[:400], "...")
