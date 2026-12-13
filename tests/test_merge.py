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
