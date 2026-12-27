"""Add the narration and captions to a silent film.

Run: python video/narrate.py            film one, the problem. Use video/clips/01.mp3 to 13.mp3, and ask ElevenLabs for the missing ones
     python video/narrate.py solution   film two, what was built. Run video/film.py first
     python video/narrate.py --draft    use the voice of this Mac, only to test the timing
     python video/narrate.py --check    print the word count and the timing, and create nothing

ElevenLabs needs ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID in .env. The result goes in video/out.
Each clip keeps its own start time from the script, so the voice cannot drift away from the picture.
"""
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VIDEO = ROOT / "video"
CLIPS, OUT = VIDEO / "clips", VIDEO / "out"
# The silent film, its script, its clips, its results, and the height of the captions. Each film has its own text at the bottom edge.
FILMS = {"problem": (VIDEO / "DisruptionReplay.mp4", "script.json", CLIPS, OUT, "replay", 74),
         "solution": (OUT / "solution" / "silent.mp4", "solution.json", CLIPS / "solution", OUT / "solution", "solution", 86)}
URL = "https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=mp3_44100_128"
MAX_SPEED = 1.1        # a larger change is easy to hear
CAPTION = 84           # characters in one caption, shown on two lines
TRIM = "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse"


def setting(name):
    found = re.search(rf"^{name}=(.*)$", (ROOT / ".env").read_text(), re.M) if (ROOT / ".env").exists() else None
    return os.getenv(name) or (found[1].strip().strip("\"'") if found else "")


def ask_elevenlabs(text, path):
    key, voice = setting("ELEVENLABS_API_KEY"), setting("ELEVENLABS_VOICE_ID")
    if not key or not voice:
        raise SystemExit(f"{path.name} is missing. Put ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID in .env, or save the clip in video/clips.")
    body = {"text": text, "model_id": setting("ELEVENLABS_MODEL") or "eleven_multilingual_v2",
            "voice_settings": {"stability": 0.6, "similarity_boost": 0.75}}
    request = urllib.request.Request(URL.format(voice=voice), json.dumps(body).encode(), {"xi-api-key": key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            path.write_bytes(response.read())
    except urllib.error.HTTPError as error:
        raise SystemExit(f"ElevenLabs answered {error.code}: {error.read().decode(errors='replace')[:300]}")


def run(*args):
    return subprocess.run([str(a) for a in args], check=True, capture_output=True, text=True).stdout


def seconds(path):
    return float(run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path))


def speed(length, room):
    """How much faster a clip must play to fit. None means that it is far too long."""
    return 1.0 if length <= room else round(length / room + 0.005, 3) if length / room + 0.005 <= MAX_SPEED else None


def parts(text):
    """Split a clip into sentences, and split a long sentence at a comma or a space."""
    out = []
    for sentence in re.split(r"(?<=[.?!]) ", text):
        while len(sentence) > CAPTION:
            cut = sentence.rfind(", ", 0, CAPTION) + 1 or sentence.rfind(" ", 0, CAPTION)
            out.append(sentence[:cut].strip())
            sentence = sentence[cut:].strip()
        out.append(sentence)
    return out


def cues(script, lengths):
    """Caption times. Inside a clip, each part gets time in proportion to its letters."""
    out = []
    for clip, length in zip(script, lengths):
        pieces, at = parts(clip["text"]), clip["start"]
        for piece in pieces:
            end = at + length * len(piece) / sum(map(len, pieces))
            out.append((at, end, piece))
            at = end
    return out


def stamp(s, mark):
    ms = round(s * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02}{mark}{ms % 1000:03}"


def main():
    film, words, clips, out, name, height = FILMS["solution" if "solution" in sys.argv else "problem"]
    script = json.loads((VIDEO / words).read_text())
    if "--check" in sys.argv:
        print(f"{len(script)} clips, {sum(len(c['text'].split()) for c in script)} words, {sum(len(c['text']) for c in script)} characters")
        return
    draft = "--draft" in sys.argv
    folder = out / "draft" if draft else clips
    for f in (folder, out):
        f.mkdir(parents=True, exist_ok=True)
    lengths, factors, late = [], [], []
    for c in script:
        source = folder / f"{c['clip']}.{'aiff' if draft else 'mp3'}"
        if draft:
            run("say", "-r", "165", "-o", source, c["text"])
        elif not source.exists():
            ask_elevenlabs(c["text"], source)
        clean = out / f"{c['clip']}.wav"
        run("ffmpeg", "-v", "error", "-y", "-i", source, "-af", TRIM, "-ar", "48000", "-ac", "1", clean)
        length, factor = seconds(clean), speed(seconds(clean), c["room"])
        print(f"{c['clip']}  {length:5.2f} s of {c['room']} s" + ("" if factor == 1 else "  too long" if factor is None else f"  played {factor} times faster"))
        late += [c["clip"]] if factor is None else []
        factors.append(factor)
        lengths.append(length / (factor or 1))
    if late:
        raise SystemExit(f"Generate these clips again with a faster voice: {', '.join(late)}")
    inputs = [x for c in script for x in ("-i", out / f"{c['clip']}.wav")]
    steps = [f"[{i + 1}]atempo={f},adelay={round(c['start'] * 1000)}[a{i}]" for i, (c, f) in enumerate(zip(script, factors))]
    mix = "".join(f"[a{i}]" for i in range(len(script))) + f"amix=inputs={len(script)}:normalize=0,apad=whole_dur={seconds(film)},loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[voice]"
    result = out / ("draft.mp4" if draft else f"{name}.mp4")
    run("ffmpeg", "-v", "error", "-y", "-i", film, *inputs, "-filter_complex", ";".join([*steps, mix]), "-map", "0:v", "-map", "[voice]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-t", seconds(film), "-movflags", "+faststart", result)
    shown = cues(script, lengths)
    (out / "captions.vtt").write_text("WEBVTT\n\n" + "\n".join(f"{stamp(a, '.')} --> {stamp(b, '.')} line:{height}%\n{t}\n" for a, b, t in shown))
    (out / "captions.srt").write_text("\n".join(f"{i}\n{stamp(a, ',')} --> {stamp(b, ',')}\n{t}\n" for i, (a, b, t) in enumerate(shown, 1)))
    print(f"Saved {result.relative_to(ROOT)}, {seconds(result):.1f} seconds")


if __name__ == "__main__":
    main()
