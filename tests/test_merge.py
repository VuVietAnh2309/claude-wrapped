"""Tests for merging several machines' data.js, on synthetic transcripts only."""
import json
import pathlib
import subprocess
import sys

import pytest

from test_collect import SCRIPTS, assistant, ts, user, utc, write_logs  # noqa: F401  (utc: autouse fixture)

sys.path.insert(0, str(SCRIPTS))
from collect import collect, write_data_js  # noqa: E402
from merge import merge, read_data_js  # noqa: E402


@pytest.fixture
def two_machines(tmp_path):
    laptop = write_logs(tmp_path / "laptop", [user(ts(3, 9, 0)), assistant(ts(3, 9, 10), tools=[("Bash", None)]),
                                              user(ts(4, 10, 0), session="s2")])
    desktop = write_logs(tmp_path / "desktop", [user(ts(5, 22, 0), session="d1"),
                                                assistant(ts(5, 22, 20), session="d1", tools=[("Bash", None)])])
    files = []
    for name, root in (("laptop", laptop), ("desktop", desktop)):
        f = tmp_path / f"{name}.js"
        write_data_js(collect(root), f)
        files.append(f)
    return files


def test_merge_recomputes_calendar_numbers(two_machines):
    a, b = (read_data_js(f) for f in two_machines)
    assert (a["best_streak"], b["best_streak"]) == (2, 1)
    m = merge([a, b])
    assert m["machines"] == 2
    assert m["range"] == ["2026-03-03", "2026-03-05"]
    assert m["active_days"] == 3 and m["best_streak"] == 3        # 3rd-4th on one machine, 5th on the other
    assert m["sessions"] == a["sessions"] + b["sessions"] == 3
    assert m["prompts"] == 3
    assert dict(m["tools"]) == {"Bash": 2}
    assert m["hours"][9] == 2 and m["hours"][22] == 2 and sum(m["hours"]) == 5
    assert m["longest_session_h"] == max(a["longest_session_h"], b["longest_session_h"])
    assert m["tokens"]["output_tokens"] == a["tokens"]["output_tokens"] + b["tokens"]["output_tokens"]
    assert m["generator"] == "claude-wrapped"


def test_demo_input_keeps_demo_label(two_machines):
    a = read_data_js(two_machines[0])
    assert merge([a, {**a, "generator": "claude-wrapped (demo data)"}])["generator"] == "claude-wrapped (demo data)"


def test_rejects_other_files(tmp_path):
    f = tmp_path / "x.js"
    f.write_text("var x = 1;")
    with pytest.raises(ValueError):
        read_data_js(f)


def test_cli(two_machines, tmp_path):
    out = tmp_path / "merged"
    subprocess.run([sys.executable, str(SCRIPTS / "merge.py"), *map(str, two_machines), "--out", str(out), "--no-open"],
                   check=True, capture_output=True)
    assert (out / "index.html").exists()
    assert read_data_js(out / "data.js")["best_streak"] == 3
    assert json.loads(json.dumps(read_data_js(out / "data.js")))      # plain JSON, numbers only


def day_part(calendar, generator="claude-wrapped"):
    """A minimal data.js-shaped dict: only the calendar matters for range / streak / busiest day."""
    return {"generator": generator, "calendar": calendar, "sessions": 1, "prompts": 1}


def test_ranges_apart_do_not_bridge_the_gap():
    laptop = day_part({"2026-03-01": 2, "2026-03-02": 2, "2026-03-03": 2})
    desktop = day_part({"2026-03-10": 5, "2026-03-11": 1})
    m = merge([laptop, desktop])
    assert m["range"] == ["2026-03-01", "2026-03-11"]
    assert m["active_days"] == 5 and m["best_streak"] == 3        # 1st–3rd; the 4th–9th gap is not bridged
    assert m["busiest_day"] == {"date": "2026-03-10", "events": 5}


def test_overlapping_days_add_up_and_count_once():
    laptop = day_part({"2026-03-01": 4, "2026-03-02": 1, "2026-03-04": 1})
    desktop = day_part({"2026-03-02": 6, "2026-03-03": 1, "2026-03-04": 1})
    m = merge([laptop, desktop])
    assert m["calendar"] == {"2026-03-01": 4, "2026-03-02": 7, "2026-03-03": 1, "2026-03-04": 2}
    assert m["active_days"] == 4                                   # a day on both machines is one active day
    assert m["best_streak"] == 4                                   # 3rd (desktop only) joins the two runs
    assert m["busiest_day"] == {"date": "2026-03-02", "events": 7}  # neither machine's own busiest day
    assert m["sessions"] == 2 and m["prompts"] == 2


def test_merging_one_file_changes_no_calendar_numbers(two_machines):
    a = read_data_js(two_machines[0])
    m = merge([a])
    for k in ("range", "active_days", "best_streak", "busiest_day", "calendar", "sessions", "prompts"):
        assert m[k] == a[k], k
