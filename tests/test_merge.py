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


# ── edge cases ──────────────────────────────────────────────────────────────

def test_nothing_to_merge():
    with pytest.raises(ValueError):
        merge([])


def test_sparse_or_older_inputs_still_merge():
    # A data.js from an older version, or a machine with no activity, may lack keys or hold nulls.
    sparse = {"generator": "claude-wrapped", "calendar": {"2026-03-01": 2}}
    nulls = {"generator": "claude-wrapped", "calendar": None, "hours": None, "weekdays": None, "tokens": None,
             "tools": None, "sessions": None, "longest_session_h": None}
    m = merge([sparse, nulls])
    assert m["active_days"] == 1 and m["range"] == ["2026-03-01", "2026-03-01"]
    assert m["hours"] == [0] * 24 and m["weekdays"] == [0] * 7
    assert m["sessions"] == 0 and m["longest_session_h"] == 0
    assert m["tools"] == [] and m["tokens"] == {}


def test_top_lists_sum_across_machines_and_keep_their_length():
    a = {"tools": [[f"T{i}", 10] for i in range(8)], "models": [["opus", 5], ["sonnet", 1]]}
    b = {"tools": [["T7", 100], ["New", 50]], "models": [["sonnet", 9]]}
    m = merge([a, b])
    assert m["tools"][0] == ("T7", 110) and m["tools"][1] == ("New", 50)
    assert len(m["tools"]) == 8                                     # still a top 8, the rest drop out
    assert dict(m["models"]) == {"sonnet": 10, "opus": 5}


def test_longest_session_is_the_longest_on_one_machine_not_a_sum():
    assert merge([{"longest_session_h": 2.5}, {"longest_session_h": 4.0}])["longest_session_h"] == 4.0


def test_reads_data_js_without_trailing_semicolon(tmp_path):
    f = tmp_path / "data.js"
    f.write_text('  window.WRAPPED = {"sessions": 3}\n\n')
    assert read_data_js(f) == {"sessions": 3}


# ── CLI ─────────────────────────────────────────────────────────────────────

def run_cli(*args):
    return subprocess.run([sys.executable, str(SCRIPTS / "merge.py"), *map(str, args), "--no-open"],
                          capture_output=True, text=True)


def test_cli_accepts_folders_holding_data_js(two_machines, tmp_path):
    dirs = []
    for i, f in enumerate(two_machines):
        d = tmp_path / f"machine{i}"
        d.mkdir()
        (d / "data.js").write_text(f.read_text())
        dirs.append(d)
    r = run_cli(*dirs, "--out", tmp_path / "out")
    assert r.returncode == 0, r.stderr
    assert "2 machines" in r.stdout and "best streak 3 days" in r.stdout
    assert read_data_js(tmp_path / "out" / "data.js")["machines"] == 2


def test_cli_with_no_active_days_prints_dashes(tmp_path):
    f = tmp_path / "empty.js"
    write_data_js({"generator": "claude-wrapped", "calendar": {}}, f)
    r = run_cli(f, "--out", tmp_path / "out")
    assert r.returncode == 0, r.stderr
    assert "0 active days (– → –)" in r.stdout


@pytest.mark.parametrize("bad", ["missing.js", "notwrapped.js"])
def test_cli_bad_input_is_a_one_line_error_not_a_traceback(tmp_path, bad):
    (tmp_path / "notwrapped.js").write_text("var x = 1;")
    r = run_cli(tmp_path / bad, "--out", tmp_path / "out")
    assert r.returncode != 0
    assert "Traceback" not in r.stderr and r.stderr.startswith("merge.py:")
    assert not (tmp_path / "out").exists()                           # nothing half-written
