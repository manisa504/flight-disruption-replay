"""Open the story page in a real browser. Run: uv run --no-project --with playwright python tests/browser_site.py [ADDRESS] [PICTURE FOLDER]"""
import functools
import glob
import http.server
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SHELL = next(iter(sorted(glob.glob(str(Path.home() / "Library/Caches/ms-playwright/chromium_headless_shell-*/*/headless_shell")))), None)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def status(url):
    try:
        return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).status
    except (urllib.error.URLError, OSError) as error:
        return getattr(error, "code", str(error))


def main():
    address = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != "local" else None
    if not address:
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT / "site"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        address = f"http://127.0.0.1:{server.server_port}/"
    failed = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=SHELL)
        for width, height in ((1280, 800), (360, 740)):
            page, problems = browser.new_page(viewport={"width": width, "height": height}), []
            page.on("console", lambda m: problems.append(m.text) if m.type == "error" else None)
            page.on("response", lambda r: problems.append(f"{r.status} {r.url}") if r.status >= 400 else None)
            page.goto(address)
            page.wait_for_timeout(800)
            checks = {"no console or network error": lambda: not problems,
                      "no sideways scroll of the page": lambda: page.evaluate("document.documentElement.scrollWidth <= innerWidth"),
                      "one main heading": lambda: page.locator("h1").count() == 1,
                      "motion button stops every loop": lambda: (page.locator("#motion").click(), page.evaluate("[...document.querySelectorAll('video.loop')].every(v => v.paused)"))[1],
                      "both films have captions": lambda: page.evaluate("[...document.querySelectorAll('video[controls]')].map(v => { v.textTracks[0].mode = 'showing'; return v.textTracks.length })") == [1, 1]}
            for name, check in checks.items():
                ok = check()
                failed += not ok
                print(f"{width}  {'pass' if ok else 'FAIL'}  {name} {problems if not ok else ''}")
            if len(sys.argv) > 2:
                for image in page.locator("img").all():
                    image.scroll_into_view_if_needed()
                page.wait_for_timeout(600)
                page.evaluate("scrollTo(0, 0)")
                page.screenshot(path=f"{sys.argv[2]}/site{width}.png", full_page=True)
                page.screenshot(path=f"{sys.argv[2]}/top{width}.png")
        for link in sorted(set(page.eval_on_selector_all("a[href^=http]", "a => a.map(x => x.href)"))):
            got = status(link)
            failed += got != 200
            print(f"link  {'pass' if got == 200 else 'FAIL'}  {link} {got}")
        browser.close()
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
