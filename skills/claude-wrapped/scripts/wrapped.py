#!/usr/bin/env python3
"""Claude Wrapped — one command.

    python3 wrapped.py                    # this year, from ~/.claude/projects → ./claude-wrapped/, opens the story
    python3 wrapped.py --year 2026        # a given year (in early January: the year that just ended)
    python3 wrapped.py --all              # everything still on disk
    python3 wrapped.py --demo             # fake data, no logs read (--demo month: a 30-day story)
    python3 wrapped.py --video            # also render claude-wrapped.mp4 + the 9:16 story PNG (needs playwright + ffmpeg)

Only aggregate numbers are written (data.js); nothing is uploaded anywhere.
"""
import argparse
import datetime as dt
import pathlib
import shutil
import sys
import webbrowser

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from collect import collect, default_root, write_data_js  # noqa: E402
from make_demo import demo  # noqa: E402

SHORT_NOTE = """  note: only {span} days of sessions on disk, so the story is titled by that span (e.g. "Your month").
  Claude Code deletes transcripts older than cleanupPeriodDays (default 30). To keep a whole year for next time,
  add this to ~/.claude/settings.json:   {{ "cleanupPeriodDays": 400 }}"""


def main(argv=None, today=None):
    today = today or dt.date.today()
    ap = argparse.ArgumentParser(description="Your year with Claude Code, as a story you can share.")
    ap.add_argument("--out", default="claude-wrapped", help="output folder (default ./claude-wrapped)")
    ap.add_argument("--year", type=int, help="calendar year (default: this year)")
    ap.add_argument("--all", action="store_true", help="use every session still on disk, not just one year")
    ap.add_argument("--projects-dir", "--root", dest="root", default=None,
                    help="Claude Code transcripts folder (default: $CLAUDE_CONFIG_DIR/projects, else ~/.claude/projects)")
    ap.add_argument("--demo", nargs="?", const="year", choices=["year", "month"],
                    help="fake data instead of your logs (a year, or 'month' for a 30-day story)")
    ap.add_argument("--video", action="store_true", help="also render an MP4 + story PNG (playwright + ffmpeg)")
    ap.add_argument("--no-open", action="store_true", help="don't open the browser")
    a = ap.parse_args(argv)
    year = a.year or today.year
    # in early January "this year" has only a few days; point at the year that just ended
    january_hint = not a.year and not a.all and not a.demo and today.month == 1

    out = pathlib.Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy2(HERE.parent / "template" / "index.html", out / "index.html")
    if a.demo:
        data = demo(year, span=a.demo)
    else:
        since, until = (None, None) if a.all else (dt.date(year, 1, 1), dt.date(year, 12, 31))
        root = a.root or default_root()
        data = collect(root, since, until)
        if not data["range"]:
            sys.exit(f"No Claude Code sessions found in {root}"
                     + ("" if a.all else f" for {year} (try " + (f"--year {year - 1} or " if january_hint else "") + "--all)")
                     + ". Try --demo to see the story with fake data.")
    write_data_js(data, out / "data.js")
    first, last = data["range"]
    print(f"{data['active_days']} active days ({first} → {last}) · {data['hours_together']} h together · "
          f"best streak {data['best_streak']} days\n→ {out / 'index.html'}")
    span = (dt.date.fromisoformat(last) - dt.date.fromisoformat(first)).days + 1
    if january_hint:
        print(f"  note: it is January, so this is {year} so far. For last year's story: --year {year - 1}")
    elif not a.demo and span < 300:
        print(SHORT_NOTE.format(span=span))
    if a.video:
        from render_video import render
        mp4, png = render(out)
        print(f"video  {mp4}\nstory  {png}")
    if not a.no_open:
        webbrowser.open((out / "index.html").as_uri())


if __name__ == "__main__":
    main()
