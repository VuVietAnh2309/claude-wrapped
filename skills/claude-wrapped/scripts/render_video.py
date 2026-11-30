#!/usr/bin/env python3
"""Render the Wrapped story to a 1080x1920 MP4 (plus the 9:16 story PNG) without any browser prompt.

    pip install playwright            # once; uses your installed Chrome, or: playwright install chromium
    python3 render_video.py ./claude-wrapped           # folder with index.html + data.js

Headless Chromium plays every slide while DevTools screencasts the frames; ffmpeg stitches them with
their real timestamps. Needs ffmpeg on PATH.
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

SLIDES, SLIDE_MS, TAIL_MS = 9, 4000, 3000


def render(folder, out_mp4=None, out_png=None):
    from playwright.sync_api import sync_playwright
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg not found — install it (brew install ffmpeg / apt install ffmpeg) or use the page's own 🎬 button.")
    folder = pathlib.Path(folder).resolve()
    out_mp4 = pathlib.Path(out_mp4 or folder / "claude-wrapped.mp4")
    out_png = pathlib.Path(out_png or folder / "claude-wrapped-story.png")
    url = (folder / "index.html").as_uri()
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        try:
            browser = p.chromium.launch(channel="chrome")       # reuse the installed Chrome when there is one
        except Exception:
            browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, accept_downloads=True)
        page.goto(url + "?export&pause")
        page.wait_for_timeout(2500)                             # fonts + three.js from the CDN
        cdp = page.context.new_cdp_session(page)
        stamps = []

        def on_frame(f):
            stamps.append(f["metadata"]["timestamp"])
            pathlib.Path(tmp, f"f{len(stamps):05d}.jpg").write_bytes(__import__("base64").b64decode(f["data"]))
            try:
                cdp.send("Page.screencastFrameAck", {"sessionId": f["sessionId"]})
            except Exception:
                pass
        cdp.on("Page.screencastFrame", on_frame)
        cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": 1080, "maxHeight": 1920})
        page.keyboard.press("Space")                            # un-pause: the story autoplays
        page.wait_for_timeout(SLIDES * SLIDE_MS + TAIL_MS)
        cdp.send("Page.stopScreencast")
        page.wait_for_timeout(400)
        with page.expect_download() as dl:                       # the 9:16 poster, same as the page's button
            page.evaluate("document.getElementById('saveStory').click()")
        dl.value.save_as(out_png)
        browser.close()
        if len(stamps) < 10:
            sys.exit("no frames captured")
        lines = []
        for i, t in enumerate(stamps):
            dur = (stamps[i + 1] - t) if i + 1 < len(stamps) else 0.5
            lines += [f"file 'f{i + 1:05d}.jpg'", f"duration {max(dur, 0.001):.4f}"]
        lines.append(f"file 'f{len(stamps):05d}.jpg'")
        pathlib.Path(tmp, "list.txt").write_text("\n".join(lines))
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", "list.txt",
                        "-vf", "fps=30,scale=1080:1920,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                        "-movflags", "+faststart", str(out_mp4)], cwd=tmp, check=True)
    return out_mp4, out_png


if __name__ == "__main__":
    mp4, png = render(sys.argv[1] if len(sys.argv) > 1 else ".")
    print(f"video  {mp4}\nstory  {png}")
