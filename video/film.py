"""Render the opening and the second half of the film: what was built, and what the tests found.

Run: uv run --no-project --with playwright python video/film.py          every frame, then two silent parts
     uv run --no-project --with playwright python video/film.py 12 45.5  only these seconds, as pictures to check

It needs the four clips from video/shots.py, the Blender half and the built demo (npm run build in demo). The numbers
come from demo/src and reports/gate4.md. Then "python video/narrate.py" joins all parts and adds voice, music and captions.
"""
import base64
import functools
import glob
import http.server
import json
import os
import re
import subprocess
import sys
import threading
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent))
from narrate import BLENDER, OPENING  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "video" / "out" / "solution"
SHELL = os.getenv("CHROMIUM") or next(iter(sorted(glob.glob(str(Path.home() / "Library/Caches/ms-playwright/chromium_headless_shell-*/*/headless_shell")))), None)
FPS, WORKERS, SHOTS = 30, 5, ("storm", "desk", "pair", "dawn")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def server(folder):
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=folder))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{s.server_port}"


def prepare():
    """Save the frames of the clips, pictures of the real demo, and the one number that the demo does not hold."""
    frames = {}
    for name in SHOTS:
        folder = WORK / "shots" / name
        if not folder.exists():
            folder.mkdir(parents=True)
            subprocess.run(["ffmpeg", "-v", "error", "-i", ROOT / "video" / "shots" / f"{name}.mp4", "-r", str(FPS), "-q:v", "2", folder / "%04d.jpg"], check=True)
        frames[name] = len(list(folder.glob("*.jpg")))
    (WORK / "clips.json").write_text(json.dumps({"fps": FPS, "frames": frames}))
    (WORK / "numbers.json").write_text(json.dumps({"came_true_pct": came_true()}))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", BLENDER, "-frames:v", "1", WORK / "first.png"], check=True)
    if (WORK / "app.json").exists():
        return
    (WORK / "app").mkdir(exist_ok=True)
    day = json.loads((ROOT / "demo" / "src" / "replay.json").read_text())
    first, last = (next(i for i, t in enumerate(day["clock"]) if t >= m) for m in (day["swaps"][0]["time"], 1245))
    with sync_playwright() as p:
        page = p.chromium.launch(executable_path=SHELL).new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=3, color_scheme="dark", reduced_motion="reduce")
        page.goto(server(ROOT / "demo" / "dist"))
        go = lambda i: page.locator("#clock").fill(str(i))  # noqa: E731
        go(first)
        page.screenshot(path=WORK / "app" / "off.png", full_page=True)
        down = page.evaluate("scrollY")     # positions must count from the top of the page
        middle = lambda b: {"x": b["x"] + b["width"] / 2, "y": b["y"] + b["height"] / 2 + down}  # noqa: E731
        places = {"button": middle(page.get_by_role("switch").first.bounding_box()), "swap": middle(page.locator(".swaps li").first.bounding_box()), "line": middle(page.locator(".timeline").bounding_box())}
        page.get_by_role("switch").first.click()
        for n, i in enumerate(range(first, last + 1)):
            go(i)
            page.screenshot(path=WORK / "app" / f"on{n:02}.png", full_page=True)
    (WORK / "app.json").write_text(json.dumps({**places, "steps": last - first + 1}))


def came_true():
    """The share of the optimizer's predicted saving that came true, in percent. The report gives both totals."""
    text = (ROOT / "reports" / "gate4.md").read_text()
    predicted, real = re.search(r"predictions add up to ([\d,]+) minutes saved. The real saving was ([\d,]+) minutes", text).groups()
    return round(100 * int(real.replace(",", "")) / int(predicted.replace(",", "")))


def render(job):
    seconds, folder = job
    with sync_playwright() as p:
        page = p.chromium.launch(executable_path=SHELL).new_page(viewport={"width": 1920, "height": 1080})
        page.on("pageerror", lambda e: print("page error:", e))
        page.goto(server(ROOT) + "/video/solution.html")
        page.wait_for_function("window.ready", timeout=60000)
        for name, t in seconds:     # a time below zero belongs to the opening
            code = "t => draw(t)" if t >= 0 else f"t => drawOpening(t + {OPENING}, {OPENING})"
            (folder / name).write_bytes(base64.b64decode(page.evaluate(code, t)))


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    prepare()
    if len(sys.argv) > 1:
        (WORK / "check").mkdir(exist_ok=True)
        render(([(f"{float(s):06.2f}.jpg", float(s)) for s in sys.argv[1:]], WORK / "check"))
        return
    last = json.loads((ROOT / "video" / "solution.json").read_text())[-1]
    first = OPENING * FPS
    frames = [(f"{i:05}.jpg", (i - first) / FPS) for i in range(first + round((last["start"] + last["room"] + 2) * FPS))]
    (WORK / "frames").mkdir(exist_ok=True)
    for old in (WORK / "frames").glob("*.jpg"):
        old.unlink()
    size = -(-len(frames) // WORKERS)
    with ProcessPoolExecutor(WORKERS) as pool:
        list(pool.map(render, [(frames[i:i + size], WORK / "frames") for i in range(0, len(frames), size)]))
    for name, start, count in (("opening", 0, first), ("silent", first, len(frames) - first)):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-start_number", str(start), "-i", WORK / "frames" / "%05d.jpg", "-frames:v", str(count),
                        "-vf", "scale=out_range=tv,format=yuv420p", "-c:v", "libx264", "-crf", "15", "-preset", "medium", WORK / f"{name}.mp4"], check=True)
    print(f"Saved {len(frames)} frames, {len(frames) / FPS:.1f} seconds")


if __name__ == "__main__":
    main()
