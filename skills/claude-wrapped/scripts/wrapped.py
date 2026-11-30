#!/usr/bin/env python3
"""Claude Wrapped — one command.

    python3 wrapped.py                    # this year, from ~/.claude/projects → ./claude-wrapped/, opens the story
    python3 wrapped.py --all              # everything still on disk
    python3 wrapped.py --demo             # fake data, no logs read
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
from collect import collect, write_data_js  # noqa: E402
from make_demo import demo  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description="Your year with Claude Code, as a story you can share.")
    ap.add_argument("--out", default="claude-wrapped", help="output folder (default ./claude-wrapped)")
    ap.add_argument("--year", type=int, default=dt.date.today().year, help="calendar year (default: this year)")
    ap.add_argument("--all", action="store_true", help="use every session still on disk, not just one year")
    ap.add_argument("--root", default="~/.claude/projects", help="Claude Code projects folder")
    ap.add_argument("--demo", action="store_true", help="fake data instead of your logs")
    ap.add_argument("--video", action="store_true", help="also render an MP4 + story PNG (playwright + ffmpeg)")
    ap.add_argument("--no-open", action="store_true", help="don't open the browser")
    a = ap.parse_args(argv)

    out = pathlib.Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy2(HERE.parent / "template" / "index.html", out / "index.html")
    if a.demo:
        data = demo(a.year)
    else:
        since, until = (None, None) if a.all else (dt.date(a.year, 1, 1), dt.date(a.year, 12, 31))
        data = collect(a.root, since, until)
        if not data["range"]:
            sys.exit(f"No Claude Code sessions found in {a.root}"
                     + ("" if a.all else f" for {a.year} (try --all)") + ". Try --demo to see the story with fake data.")
    write_data_js(data, out / "data.js")
    first, last = data["range"]
    print(f"{data['active_days']} active days ({first} → {last}) · {data['hours_together']} h together · "
          f"best streak {data['best_streak']} days\n→ {out / 'index.html'}")
    if not a.all and not a.demo and first > f"{a.year}-01-31":
        print("  note: Claude Code deletes old transcripts (setting cleanupPeriodDays, default 30 days), so earlier "
              "months may be missing. Raise it in ~/.claude/settings.json to keep next year complete.")
    if a.video:
        from render_video import render
        mp4, png = render(out)
        print(f"video  {mp4}\nstory  {png}")
    if not a.no_open:
        webbrowser.open((out / "index.html").as_uri())


if __name__ == "__main__":
    main()
