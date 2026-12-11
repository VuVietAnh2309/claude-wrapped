"""render_video.check_tools fails fast with a readable message instead of a traceback after a 40 s recording."""
import pathlib
import sys
import types

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "skills" / "claude-wrapped" / "scripts"))
import render_video  # noqa: E402


@pytest.fixture
def fake_playwright(monkeypatch):
    pkg = types.ModuleType("playwright")
    monkeypatch.setitem(sys.modules, "playwright", pkg)
    monkeypatch.setitem(sys.modules, "playwright.sync_api", types.ModuleType("playwright.sync_api"))


def fake_ffmpeg(tmp_path, monkeypatch, code):
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    exe = bin_ / "ffmpeg"
    exe.write_text(f"#!/bin/sh\nexit {code}\n")
    exe.chmod(0o755)
    monkeypatch.setenv("PATH", str(bin_))


@pytest.mark.skipif(sys.platform == "win32", reason="shell-script stand-in for ffmpeg")
def test_broken_ffmpeg_is_caught_before_recording(tmp_path, monkeypatch, fake_playwright):
    fake_ffmpeg(tmp_path, monkeypatch, 134)            # what a dyld "Library not loaded" abort looks like
    with pytest.raises(SystemExit) as e:
        render_video.check_tools()
    assert "does not run" in str(e.value) and "brew reinstall ffmpeg" in str(e.value)


@pytest.mark.skipif(sys.platform == "win32", reason="shell-script stand-in for ffmpeg")
def test_working_ffmpeg_passes(tmp_path, monkeypatch, fake_playwright):
    fake_ffmpeg(tmp_path, monkeypatch, 0)
    render_video.check_tools()                         # no SystemExit


def test_missing_ffmpeg(tmp_path, monkeypatch, fake_playwright):
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(SystemExit, match="ffmpeg not found"):
        render_video.check_tools()


def test_missing_playwright(monkeypatch):
    monkeypatch.setitem(sys.modules, "playwright", None)   # makes the import raise ImportError
    monkeypatch.setitem(sys.modules, "playwright.sync_api", None)
    with pytest.raises(SystemExit, match="pip install playwright"):
        render_video.check_tools()
