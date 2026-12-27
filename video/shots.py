"""Make the illustration shots of the second film with Higgsfield.

Run: python video/shots.py price            print what the shots cost, and create nothing
     python video/shots.py stills [name]    make one still image for each shot (cheap)
     python video/shots.py motion [name]    turn each still into a 1080p clip (costs more)

HIGGSFIELD_API_KEY in .env holds the key id and the secret with a colon between them.
A file that exists is never made again. Delete it first to pay for a new one.
"""
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from narrate import VIDEO, setting  # noqa: E402

API = "https://api.higgsfield.ai"
STILL, CLIP = "/xai/grok-imagine-image-2.0", "/kling-video/v3.0/pro/image-to-video"
SHOTS = VIDEO / "shots"
DONE = {"completed", "failed", "nsfw", "canceled"}


def call(url, body=None):
    if not url.startswith(API + "/"):
        raise SystemExit("The key is only sent to the Higgsfield API.")
    headers = {"Authorization": "Key " + setting("HIGGSFIELD_API_KEY"), "Content-Type": "application/json", "User-Agent": "python-client"}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode() if body else None, headers), timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as error:
        raise SystemExit(f"Higgsfield answered {error.code}: {error.read().decode(errors='replace')[:300]}")


def upload(path):
    """Give a local image an address that the video model can read."""
    slot = call(API + "/files/generate-upload-url", {"content_type": "image/jpeg"})
    headers = {"Content-Type": "image/jpeg", **slot["upload_headers"]}
    urllib.request.urlopen(urllib.request.Request(slot["upload_url"], path.read_bytes(), headers, method="PUT"), timeout=120).close()
    return slot["public_url"]


def fetch(url, path):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "python-client"}), timeout=300) as r:
        path.write_bytes(r.read())


def finish(jobs):
    """Wait for every job, then save the results."""
    while jobs:
        time.sleep(6)
        for path, job in list(jobs.items()):
            now = call(job["status_url"])
            if now["status"] not in DONE:
                continue
            del jobs[path]
            if now["status"] != "completed":
                print(f"{path.name}: {now['status']}, not charged")
                continue
            raw = path.with_suffix(".raw")
            fetch(now["video"]["url"] if "video" in now else now["images"][0]["url"], raw)
            if path.suffix == ".jpg":
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080", "-q:v", "2", path], check=True)
                raw.unlink()
            else:
                raw.rename(path)
            print(f"Saved {path.name}")


def main():
    step, plan = sys.argv[1] if len(sys.argv) > 1 else "price", json.loads((VIDEO / "shots.json").read_text())
    chosen = {k: v for k, v in plan["shots"].items() if len(sys.argv) < 3 or k in sys.argv[2:]}
    if step == "price":
        print("One still:", call(f"{API}/estimate{STILL}", {"prompt": "x", "resolution": "2k", "aspect_ratio": "16:9"}))
        print("Clips:", sum(s["seconds"] for s in chosen.values()), "seconds.", call(f"{API}/estimate{CLIP}", {"prompt": "x", "image_url": "https://example.com/a.jpg", "duration": 8, "sound": "off"}))
        return
    SHOTS.mkdir(exist_ok=True)
    jobs = {}
    for name, shot in chosen.items():
        path = SHOTS / f"{name}.{'jpg' if step == 'stills' else 'mp4'}"
        if path.exists():
            continue
        jobs[path] = call(API + STILL, {"prompt": f"{shot['image']} {plan['style']}", "resolution": "2k", "aspect_ratio": "16:9", "quality": "medium"}) if step == "stills" \
            else call(API + CLIP, {"prompt": shot["motion"], "image_url": upload(SHOTS / f"{name}.jpg"), "duration": shot["seconds"], "sound": "off"})
    finish(jobs)


if __name__ == "__main__":
    main()
