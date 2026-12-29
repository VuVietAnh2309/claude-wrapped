"""Tests for the log collector, on synthetic transcripts only (never the real ~/.claude)."""
import datetime as dt
import json
import os
import pathlib
import subprocess
import sys
import time

import pytest

SCRIPTS = pathlib.Path(__file__).resolve().parents[1] / "skills" / "claude-wrapped" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from collect import collect, default_root, write_data_js  # noqa: E402
from make_demo import demo  # noqa: E402

SECRET_PROMPT = "please refactor the payroll service"
SECRET_PATH = "/home/alice/acme-payroll/src/salary_calc.py"
PROJECT = "-home-alice-acme-payroll"


@pytest.fixture(autouse=True)
def utc(monkeypatch):
    """collect() buckets by local time; pin it so hour/day assertions don't depend on the runner."""
    monkeypatch.setenv("TZ", "UTC")
    time.tzset()
    yield
    monkeypatch.delenv("TZ")
    time.tzset()


def ts(day, hh, mm=0):
    return f"2026-03-{day:02d}T{hh:02d}:{mm:02d}:00.000Z"


def user(t, session="s1", text=SECRET_PROMPT):
    return {"type": "user", "timestamp": t, "sessionId": session, "message": {"role": "user", "content": text}}


def tool_result(t, session="s1"):
    return {"type": "user", "timestamp": t, "sessionId": session,
            "message": {"role": "user", "content": [{"type": "tool_result", "content": "ok"}]}}


def assistant(t, session="s1", tools=(), model="claude-opus-4", out=100):
    content = [{"type": "text", "text": "sure"}] + [
        {"type": "tool_use", "name": name, "input": {"file_path": path} if path else {"command": "ls"}} for name, path in tools]
    return {"type": "assistant", "timestamp": t, "sessionId": session,
            "message": {"role": "assistant", "model": model, "content": content,
                        "usage": {"input_tokens": 10, "output_tokens": out, "cache_read_input_tokens": 1000}}}


def write_logs(root, records, project=PROJECT, name="a.jsonl", junk=()):
    d = root / project
    d.mkdir(parents=True, exist_ok=True)
    with open(d / name, "w") as fh:
        for line in junk:
            fh.write(line + "\n")
        for r in records:
            fh.write(json.dumps(r) + "\n")
    return root


@pytest.fixture
def logs(tmp_path):
    recs = [
        # 3 March: one session, three events 10 min apart -> 20 focused minutes
        user(ts(3, 9, 0)),
        assistant(ts(3, 9, 10), tools=[("Edit", SECRET_PATH), ("Bash", None)]),
        tool_result(ts(3, 9, 20)),
        # 4 March: an hour-long idle gap breaks the stretch -> only 15 min counted
        user(ts(4, 22, 0), session="s2"),
        assistant(ts(4, 22, 15), session="s2", tools=[("Write", "/x/notes.md")]),
        assistant(ts(4, 23, 30), session="s2", tools=[("Read", "/x/y.ts")]),
        # 6 March (5th skipped): breaks the streak
        user(ts(6, 14, 0), session="s3"),
        assistant(ts(6, 14, 5), session="s3", tools=[("Edit", "/x/app.TS"), ("Grep", None)], model="<synthetic>"),
    ]
    junk = ["not json at all", json.dumps({"type": "summary", "summary": "x"}), json.dumps({"type": "user"})]
    return write_logs(tmp_path, recs, junk=junk)


def test_counts(logs):
    d = collect(logs)
    assert d["range"] == ["2026-03-03", "2026-03-06"]
    assert d["active_days"] == 3
    assert d["calendar"] == {"2026-03-03": 3, "2026-03-04": 3, "2026-03-06": 2}
    assert d["best_streak"] == 2                     # 3rd + 4th; the 6th starts a new run
    assert d["sessions"] == 3
    assert d["projects"] == 1
    assert d["prompts"] == 3                         # typed prompts only, tool results are not prompts
    assert d["busiest_day"]["events"] == 3


def test_focused_time_ignores_idle_gaps(logs):
    d = collect(logs)
    # 20 min (3rd) + 15 min (4th, the 75-min gap is idle) + 5 min (6th) = 40 min
    assert d["longest_session_h"] == round(20 / 60, 1)
    assert d["hours_together"] == round(40 / 60)


def test_hours_weekdays_tools_languages(logs):
    d = collect(logs)
    assert d["hours"][9] == 3 and d["hours"][22] == 2 and d["hours"][23] == 1 and d["hours"][14] == 2
    assert sum(d["hours"]) == sum(d["weekdays"]) == 8
    assert dict(d["tools"]) == {"Edit": 2, "Bash": 1, "Write": 1, "Read": 1, "Grep": 1}
    # only edit tools count; extensions are case-insensitive
    assert dict(d["languages"]) == {"Python": 1, "Markdown": 1, "TypeScript": 1}


def test_mcp_tools_count_as_one_label_without_server_names(tmp_path):
    """mcp__<server>__<tool>: the server name is user-chosen (a company, a client), so it must not reach data.js."""
    root = write_logs(tmp_path, [
        assistant(ts(3, 9, 0), tools=[("mcp__acme-payroll__query_db", None), ("mcp__acme-payroll__export", None)]),
        assistant(ts(3, 9, 5), tools=[("mcp__claude_ai_Gmail__search_threads", None), ("Bash", None)]),
    ])
    d = collect(root)
    assert dict(d["tools"]) == {"MCP": 3, "Bash": 1}
    write_data_js(d, tmp_path / "data.js")
    text = (tmp_path / "data.js").read_text()
    assert "acme" not in text and "Gmail" not in text and "mcp__" not in text


def test_tokens_and_models(logs):
    d = collect(logs)
    assert d["tokens"] == {"input_tokens": 40, "output_tokens": 400, "cache_read_input_tokens": 4000}
    assert dict(d["models"]) == {"claude-opus-4": 3}     # "<synthetic>" placeholders are skipped


def test_date_window(logs):
    d = collect(logs, since=dt.date(2026, 3, 4), until=dt.date(2026, 3, 4))
    assert d["range"] == ["2026-03-04", "2026-03-04"]
    assert d["active_days"] == 1


def test_new_year_follows_local_time(tmp_path, monkeypatch):
    """A session across midnight on New Year's Eve in UTC+7: each half lands in its own local year."""
    monkeypatch.setenv("TZ", "ICT-7")                # POSIX form of UTC+7, no tz database needed
    time.tzset()
    write_logs(tmp_path, [
        user("2026-12-31T16:30:00.000Z"),             # 23:30 on 31/12/2026 local
        assistant("2026-12-31T16:50:00.000Z"),        # 23:50
        user("2026-12-31T17:00:00.000Z"),             # 00:00 on 01/01/2027: midnight belongs to the new year
        assistant("2026-12-31T17:20:00.000Z"),        # 00:20
    ])
    y2026 = collect(tmp_path, dt.date(2026, 1, 1), dt.date(2026, 12, 31))
    y2027 = collect(tmp_path, dt.date(2027, 1, 1), dt.date(2027, 12, 31))
    everything = collect(tmp_path)
    assert y2026["calendar"] == {"2026-12-31": 2} and y2026["hours"][23] == 2
    assert y2027["calendar"] == {"2027-01-01": 2} and y2027["hours"][0] == 2
    assert everything["calendar"] == {"2026-12-31": 2, "2027-01-01": 2}
    assert everything["best_streak"] == 2            # 31/12 -> 01/01 is a streak across the year change
    # the session is counted in both years, but each year only gets its own stretch of it
    assert y2026["sessions"] == y2027["sessions"] == everything["sessions"] == 1
    assert y2026["longest_session_h"] == round(20 / 60, 1)
    assert y2027["longest_session_h"] == round(20 / 60, 1)
    assert everything["longest_session_h"] == round(50 / 60, 1)
    # same split through the command line (the subprocess inherits TZ)
    r = subprocess.run([sys.executable, str(SCRIPTS / "collect.py"), "--root", str(tmp_path), "--year", "2027", "--json"],
                       capture_output=True, text=True, check=True)
    assert json.loads(r.stdout)["calendar"] == {"2027-01-01": 2}


def test_empty_root(tmp_path):
    d = collect(tmp_path)
    assert d["range"] is None and d["active_days"] == 0 and d["calendar"] == {}


def test_skips_odd_lines(tmp_path):
    """Truncated lines, non-object JSON and non-string timestamps are skipped, not fatal (#8)."""
    junk = ['{"type": "user", "timest', "[1, 2]", "42", "null",
            json.dumps({"type": "user", "timestamp": 123, "sessionId": "s9"}),
            json.dumps({"type": "assistant", "timestamp": ["2026-03-03"]})]
    write_logs(tmp_path, [user(ts(3, 9, 0)), user(ts(3, 9, 5))], junk=junk)
    d = collect(tmp_path)
    assert d["active_days"] == 1 and d["prompts"] == 2 and d["sessions"] == 1


def test_claude_config_dir(logs, tmp_path, monkeypatch):
    """CLAUDE_CONFIG_DIR moves the transcripts; collect() and --projects-dir follow it."""
    cfg = tmp_path / "cfg"
    (cfg / "projects").mkdir(parents=True)
    (logs / PROJECT).rename(cfg / "projects" / PROJECT)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(cfg))
    assert collect()["active_days"] == 3
    monkeypatch.delenv("CLAUDE_CONFIG_DIR")
    out = subprocess.run([sys.executable, str(SCRIPTS / "collect.py"), "--projects-dir", str(cfg / "projects"), "--json"],
                         capture_output=True, text=True, check=True).stdout
    assert json.loads(out)["active_days"] == 3



def test_transcript_folder_order(logs, tmp_path, monkeypatch):
    """--projects-dir beats CLAUDE_CONFIG_DIR, which beats ~/.claude/projects."""
    home, cfg, other = tmp_path / "home", tmp_path / "cfg", tmp_path / "elsewhere"
    (home / ".claude" / "projects").mkdir(parents=True)
    (cfg / "projects").mkdir(parents=True)
    (logs / PROJECT).rename(home / ".claude" / "projects" / PROJECT)                 # 3 days under ~/.claude
    write_logs(cfg / "projects", [user(ts(10, 9, 0))])                                 # 1 day under CLAUDE_CONFIG_DIR
    write_logs(other, [user(ts(20, 9, 0)), user(ts(21, 9, 0))])                        # 2 days elsewhere
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    assert default_root() == "~/.claude/projects" and collect()["active_days"] == 3

    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(cfg))
    assert collect()["active_days"] == 1

    env = {**os.environ, "HOME": str(home), "CLAUDE_CONFIG_DIR": str(cfg)}
    for flag in ("--projects-dir", "--root"):                                          # --root is the old alias
        out = subprocess.run([sys.executable, str(SCRIPTS / "collect.py"), flag, str(other), "--json"],
                             capture_output=True, text=True, check=True, env=env).stdout
        assert json.loads(out)["active_days"] == 2
    r = subprocess.run([sys.executable, str(SCRIPTS / "wrapped.py"), "--projects-dir", str(other), "--year", "2026",
                        "--out", str(tmp_path / "out"), "--no-open"], capture_output=True, text=True, check=True, env=env)
    assert "2 active days" in r.stdout


def test_missing_folder_names_the_folder_it_tried(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "cfg"))
    r = subprocess.run([sys.executable, str(SCRIPTS / "wrapped.py"), "--year", "2026", "--out", str(tmp_path / "out"),
                        "--no-open"], capture_output=True, text=True)
    assert r.returncode != 0 and str(tmp_path / "cfg" / "projects") in r.stderr and "--demo" in r.stderr

def test_numbers_only(logs, tmp_path):
    """The privacy promise: no prompt text, file names, paths or project names in the output."""
    out = tmp_path / "data.js"
    write_data_js(collect(logs), out)
    blob = out.read_text()
    assert blob.startswith("window.WRAPPED = ")
    for secret in (SECRET_PROMPT, "payroll", "salary_calc", "alice", "acme", "notes", "app.TS", "sure"):
        assert secret not in blob


@pytest.mark.parametrize("span", ["year", "month"])
def test_demo_has_the_same_shape(logs, span):
    real, fake = collect(logs), demo(2026, span=span)
    assert set(fake) == set(real)
    assert len(fake["hours"]) == 24 and len(fake["weekdays"]) == 7
    first, last = (dt.date.fromisoformat(x) for x in fake["range"])
    assert (last - first).days + 1 > (300 if span == "year" else 0) and ((last - first).days < 31 or span == "year")


def test_cli_end_to_end(logs, tmp_path):
    out = tmp_path / "out"
    r = subprocess.run([sys.executable, str(SCRIPTS / "wrapped.py"), "--root", str(logs), "--year", "2026",
                        "--out", str(out), "--no-open"], capture_output=True, text=True, check=True)
    assert "3 active days" in r.stdout and "cleanupPeriodDays" in r.stdout      # short span -> settings hint
    assert (out / "index.html").exists()
    data = json.loads((out / "data.js").read_text().removeprefix("window.WRAPPED = ").rstrip().rstrip(";"))
    assert data["active_days"] == 3


def test_cli_demo_month(tmp_path):
    r = subprocess.run([sys.executable, str(SCRIPTS / "wrapped.py"), "--demo", "month", "--out", str(tmp_path), "--no-open"],
                       capture_output=True, text=True, check=True)
    assert "cleanupPeriodDays" not in r.stdout        # no settings nag for demo data
    assert '"claude-wrapped (demo data)"' in (tmp_path / "data.js").read_text()


def test_cli_demo_month_is_thirty_days(tmp_path):
    subprocess.run([sys.executable, str(SCRIPTS / "wrapped.py"), "--demo", "month", "--out", str(tmp_path), "--no-open"],
                   capture_output=True, text=True, check=True)
    data = json.loads((tmp_path / "data.js").read_text().removeprefix("window.WRAPPED = ").rstrip().rstrip(";"))
    first, last = (dt.date.fromisoformat(x) for x in data["range"])
    assert (last - first).days + 1 <= 30 and 0 < data["active_days"] <= 30   # under the page's 45-day "month" cut
    assert all(first.isoformat() <= d <= last.isoformat() for d in data["calendar"])


def test_page_has_keep_history_tip():
    """The last slide tells real (non-demo) users with a short history how to keep a year; exports hide it."""
    html = (SCRIPTS.parent / "template" / "index.html").read_text()
    assert 'id="keepTip"' in html and "cleanupPeriodDays" in html
    assert "!isDemo && span < 300" in html
    assert html.count("#keepTip { visibility: hidden; }") == 2                # ?export page and tab recording
