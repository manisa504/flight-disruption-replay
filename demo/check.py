"""Use the built demo in a real browser at two widths and by keyboard. Saves reports/gate7_checks.json.

Run: uv run --no-project --with playwright python demo/check.py URL [screenshot folder]
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "demo" / "src" / "replay.json").read_text())


def main():
    url, shots = sys.argv[1], Path(sys.argv[2]) if len(sys.argv) > 2 else None
    checks, errors, calls = [], [], []
    add = lambda name, ok, detail="": checks.append({"check": name, "passed": bool(ok), "detail": str(detail)})
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width, height in ((1280, 900), (360, 740)):
            page = browser.new_page(viewport={"width": width, "height": height})
            page.on("console", lambda m: errors.append(m.text) if m.type in ("error", "warning") else None)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url, wait_until="networkidle")
            page.on("request", lambda r: calls.append(r.url))
            total = lambda: [int(x.replace(",", "")) for x in page.locator(".score b").all_inner_texts()]
            if shots:
                page.screenshot(path=str(shots / f"replay_{width}.png"), full_page=True)
            add(f"{width} px: the first screen shows the clock and the map", page.locator("figure svg").bounding_box()["y"] < height)
            # Keyboard only from here: reach the clock, go to the end, then reach each switch.
            def tab_to(selector):
                for _ in range(60):
                    page.keyboard.press("Tab")
                    if page.evaluate("s => document.activeElement.matches(s)", selector):
                        return True
                return False
            add(f"{width} px: the clock is reached by keyboard", tab_to("#clock"))
            page.keyboard.press("End")
            add(f"{width} px: end total with no swap", total() == [DATA["totals"]["000"]] * 2, total())
            for n in range(3):
                tab_to("[role=switch]")
                page.keyboard.press("Space")
                key = "1" * (n + 1) + "0" * (2 - n)
                add(f"{width} px: total with swaps {key}", total() == [DATA["totals"]["000"], DATA["totals"][key]], total())
            if shots:
                page.screenshot(path=str(shots / f"end_{width}.png"), full_page=True)
            page.focus("#clock")
            page.keyboard.press("Home")
            add(f"{width} px: swaps are locked before their time", page.locator("[role=switch]:disabled").count() == 3 and total() == [0, 0], total())
            for name in ("Full test", "Weather outlook", "Replay"):
                page.get_by_role("button", name=name, exact=True).press("Enter")
                wide = page.evaluate("document.documentElement.scrollWidth")
                add(f"{width} px: {name} fits the screen", wide <= width, f"{wide} px")
                if shots:
                    page.screenshot(path=str(shots / f"{name.split()[0].lower()}_view_{width}.png"), full_page=True)
            small = page.evaluate("[...document.querySelectorAll('button')].filter(b => b.offsetHeight < 44).length")
            add(f"{width} px: every button is at least 44 px high", small == 0, small)
        browser.close()
    add("no console error or warning", not errors, errors[:3])
    add("no network call after load", not calls, calls[:3])
    for c in checks:
        print("PASS" if c["passed"] else "FAIL", c["check"], c["detail"])
    (ROOT / "reports" / "gate7_checks.json").write_text(json.dumps({"checks": checks}, indent=2) + "\n")
    sys.exit(0 if all(c["passed"] for c in checks) else 1)


if __name__ == "__main__":
    main()
