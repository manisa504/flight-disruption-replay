"""Make the README pictures: record the public demo, draw the banner and buttons, and turn film clips into GIFs.

Run from the repository root: uv run --no-project --with playwright python docs/make_media.py
It needs ffmpeg and the Chromium of Playwright. Nothing in the demo is edited: every frame is a screenshot of the public address.
"""
import base64
import glob
import subprocess
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT, SITE = ROOT / "docs" / "media", ROOT / "site" / "media"
DEMO = "https://disruption-replay.vercel.app"
SHELL = next(iter(sorted(glob.glob(str(Path.home() / "Library/Caches/ms-playwright/chromium_headless_shell-*/*/headless_shell")))), None)
FONT = "font-family:'Helvetica Neue',Helvetica,Arial,sans-serif"
picture = lambda name: "data:image/jpeg;base64," + base64.b64encode((SITE / name).read_bytes()).decode()  # noqa: E731


def gif(source, target, width, rate, colors, before=()):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *before, "-i", str(source), "-filter_complex",
                    f"fps={rate},scale={width}:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors={colors}:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle",
                    str(target)], check=True)


def app(browser):
    page = browser.new_page(viewport={"width": 1280, "height": 885})
    page.goto(DEMO)
    page.wait_for_timeout(1500)
    slider = page.locator("input[type=range]")
    with tempfile.TemporaryDirectory() as folder:
        shots = 0

        def shoot(times=1):
            nonlocal shots
            slider.blur()
            page.wait_for_timeout(60)
            data = page.screenshot()
            for _ in range(times):
                (Path(folder) / f"{shots:03}.png").write_bytes(data)
                shots += 1
        while int(slider.input_value()) > 23:
            slider.press("ArrowLeft")
        shoot(4)
        switches = {24, 44, 48}
        while int(slider.input_value()) < 96:
            slider.press("ArrowRight")
            now = int(slider.input_value())
            if now in switches:
                page.locator("button", has_text="Off").first.click()
                shoot(4)
            elif now % 2 == 0:
                shoot()
        shoot(14)
        while int(slider.input_value()) > 72:
            slider.press("ArrowLeft")
        slider.blur()
        page.get_by_text("Each row is one aircraft").locator("xpath=..").screenshot(path=OUT / "app-aircraft.png")
        gif(Path(folder) / "%03d.png", OUT / "app.gif", 1000, 8, 96, ("-framerate", "8"))
    page.close()
    page = browser.new_page(viewport={"width": 1280, "height": 885}, device_scale_factor=1.5)
    page.goto(DEMO)
    page.wait_for_timeout(1500)
    for tab, name, height in (("Full test", "app-test", 818), ("Weather outlook", "app-outlook", 885)):
        page.get_by_role("button", name=tab).click()
        page.wait_for_timeout(500)
        page.screenshot(path=OUT / f"{name}.png", clip={"x": 0, "y": 0, "width": 1280, "height": height})
    page.close()


def drawn(browser, name, width, height, body, clear=False):
    page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=2)
    page.set_content(f"<style>*{{box-sizing:border-box;margin:0}}body{{{FONT};width:{width}px;height:{height}px;overflow:hidden}}</style>{body}")
    page.wait_for_timeout(300)
    kind = {"type": "jpeg", "quality": 86} if name.endswith("jpg") else {"omit_background": clear}
    page.screenshot(path=OUT / name, **kind)
    page.close()


def banner(browser):
    numbers = "".join(f"<div style='max-width:215px'><b style='font-size:44px;color:{c}'>{n}</b><br><span style='font-size:16px;color:#d5e0ea;line-height:1.35;display:block'>{t}</span></div>" for n, t, c in (
        ("41.6%", "of US delay minutes came from late aircraft, June to September 2026", "#ffd21a"), ("20", "real storm days, held out and scored once", "#fff"), ("2.45%", "of simulated delay removed by the optimizer", "#fff")))
    drawn(browser, "banner.jpg", 1280, 460, f"""<div style="height:460px;padding:44px 56px;color:#fff;border-bottom:8px solid #ffd21a;background:linear-gradient(90deg,rgb(11 20 30/.94) 0 38%,rgb(11 20 30/.25) 85%),url({picture('apron.jpg')}) center 62%/cover">
      <span style="background:#ffd21a;color:#0b141e;font-weight:700;font-size:19px;padding:6px 14px">Disruption Replay</span>
      <h1 style="font-size:58px;line-height:1.05;letter-spacing:-1.5px;margin:24px 0 34px">One late aircraft<br>delays the next flight.</h1>
      <div style="display:flex;gap:44px">{numbers}</div>
      <span style="position:absolute;right:20px;bottom:18px;font-size:13px;color:#d5e0ea">Background: illustration made with AI</span></div>""")
    for name, text, style in (("button-app.png", "Open the live app", "background:#ffd21a;color:#0b141e"), ("button-story.png", "Read the story", "background:#12304d;color:#fff"), ("button-film.png", "Watch the film", "background:#12304d;color:#fff")):
        drawn(browser, name, 230, 54, f"<div style='height:54px;border-radius:8px;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:20px;{style}'>{text}</div>", clear=True)
    drawn(browser, "film.jpg", 1280, 720, f"""<div style="height:720px;background:url({picture('poster.jpg')}) center/cover;display:flex;align-items:center;justify-content:center">
      <div style="width:130px;height:130px;border-radius:50%;background:#ffd21a;display:flex;align-items:center;justify-content:center;padding-left:12px"><i style="border-left:52px solid #0b141e;border-top:32px solid transparent;border-bottom:32px solid transparent"></i></div>
      <span style="position:absolute;left:28px;bottom:26px;background:rgb(11 20 30/.88);color:#fff;font-size:26px;padding:6px 14px;border-radius:6px">3:55</span></div>""")


def main():
    OUT.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=SHELL)
        app(browser)
        banner(browser)
        browser.close()
    for name in ("storm", "chain", "swap", "compare"):
        gif(SITE / f"{name}.mp4", OUT / f"{name}.gif", 480, 8, 64, ("-t", "7"))


if __name__ == "__main__":
    main()
