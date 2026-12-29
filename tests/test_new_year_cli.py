"""wrapped.py in January: the default year has only a few days, so it points at the year that just ended."""
import datetime as dt
import sys

import pytest

from test_collect import SCRIPTS, assistant, user, utc, write_logs  # noqa: F401  (utc: autouse fixture)

sys.path.insert(0, str(SCRIPTS))
import wrapped  # noqa: E402

JAN_2 = dt.date(2027, 1, 2)


@pytest.fixture
def last_year_only(tmp_path):
    return write_logs(tmp_path / "logs", [user("2026-12-30T09:00:00.000Z"), assistant("2026-12-30T09:10:00.000Z")])


def run(root, out, *extra, today=JAN_2):
    return wrapped.main(["--root", str(root), "--out", str(out), "--no-open", *extra], today=today)


def test_january_with_no_sessions_yet_suggests_last_year(last_year_only, tmp_path):
    with pytest.raises(SystemExit) as e:
        run(last_year_only, tmp_path / "out")
    assert "for 2027 (try --year 2026 or --all)" in str(e.value)


def test_january_story_prints_the_reminder(last_year_only, tmp_path, capsys):
    write_logs(last_year_only, [user("2027-01-01T10:00:00.000Z")], name="b.jsonl")
    run(last_year_only, tmp_path / "out")
    assert "--year 2026" in capsys.readouterr().out
    assert '"2027-01-01"' in (tmp_path / "out" / "data.js").read_text()


def test_explicit_year_or_other_months_print_no_reminder(last_year_only, tmp_path, capsys):
    run(last_year_only, tmp_path / "a", "--year", "2026")
    assert "it is January" not in capsys.readouterr().out
    assert '"2026-12-30"' in (tmp_path / "a" / "data.js").read_text()
    with pytest.raises(SystemExit) as e:                         # March: the plain hint, as before
        run(last_year_only, tmp_path / "b", today=dt.date(2027, 3, 2))
    assert "for 2027 (try --all)" in str(e.value)
