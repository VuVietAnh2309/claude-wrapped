"""merge.py writes numbers only: whatever extra keys an input data.js carries, the merged data.js has the
same fields as collect() (plus `machines`), and no prompt, path or project name from the transcripts."""
import datetime as dt
import sys

from test_collect import (PROJECT, SCRIPTS, SECRET_PATH, SECRET_PROMPT, assistant, tool_result, ts, user, utc,  # noqa: F401
                          write_logs)

sys.path.insert(0, str(SCRIPTS))
from collect import collect, write_data_js  # noqa: E402
from merge import main, read_data_js  # noqa: E402


def machine(tmp_path, name, day):
    root = write_logs(tmp_path / name, [user(ts(day, 9, 0)),
                                        assistant(ts(day, 9, 10), tools=[("Edit", SECRET_PATH), ("Bash", None)]),
                                        tool_result(ts(day, 9, 20))])
    return collect(root)


def merged(tmp_path, *parts):
    """Write each aggregate as data.js, run merge.py's CLI on them, return the merged data.js path."""
    files = []
    for i, data in enumerate(parts):
        f = tmp_path / f"m{i}.js"
        write_data_js(data, f)
        files.append(str(f))
    return main(files + ["--out", str(tmp_path / "merged"), "--no-open"]) / "data.js"


def test_merged_file_has_only_known_fields_and_no_secrets(tmp_path):
    laptop, desktop = machine(tmp_path, "laptop", 3), machine(tmp_path, "desktop", 5)
    # an older or hand-edited data.js may carry extra keys: they must not be passed through
    desktop = {**desktop, "notes": SECRET_PROMPT, "project": PROJECT, "files": [SECRET_PATH], "root": str(tmp_path)}
    out = merged(tmp_path, laptop, desktop)
    text = out.read_text()
    for secret in (SECRET_PROMPT, SECRET_PATH, PROJECT, "salary_calc", "alice", str(tmp_path)):
        assert secret not in text, secret

    m = read_data_js(out)
    assert set(m) == set(laptop) | {"machines"}
    assert m["generator"] == "claude-wrapped"


def test_merged_values_are_numbers_dates_and_names(tmp_path):
    m = read_data_js(merged(tmp_path, machine(tmp_path, "a", 3), machine(tmp_path, "b", 4)))
    num = (int, float)
    for k in ("machines", "active_days", "best_streak", "sessions", "projects", "prompts", "hours_together",
              "longest_session_h"):
        assert isinstance(m[k], num), k
    assert all(isinstance(v, int) for v in m["hours"]) and len(m["hours"]) == 24
    assert all(isinstance(v, int) for v in m["weekdays"]) and len(m["weekdays"]) == 7
    for day, n in m["calendar"].items():
        dt.date.fromisoformat(day)                     # every calendar key is an ISO date
        assert isinstance(n, int)
    assert m["range"] == ["2026-03-03", "2026-03-04"]
    for k in ("tools", "languages", "models"):         # top lists: [name, count], names are labels, not paths
        for name, n in m[k]:
            assert isinstance(name, str) and "/" not in name and isinstance(n, int)
    assert all(k.endswith("tokens") and isinstance(v, int) for k, v in m["tokens"].items())
