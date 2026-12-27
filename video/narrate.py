"""Join the parts of the film and add the narration, the music and the captions.

Run: python video/narrate.py            make video/out/film.mp4. Ask ElevenLabs for each voice clip and the music that are missing
     python video/narrate.py --draft    use the voice of this Mac and no music, only to test the timing
     python video/narrate.py --check    print the word count and the timing, and create nothing

ElevenLabs needs ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID in .env. Run video/film.py first.
The film has three parts: an opening with music, the problem (Blender) and what was built (video/film.py).
Each clip keeps its own start time from script.json or solution.json, so the voice cannot drift away from the picture.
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
BLENDER, WORK = VIDEO / "DisruptionReplay.mp4", OUT / "solution"
OPENING, PROBLEM = 5, 120      # seconds of the opening and of the Blender half
DUCK = 0.28                    # the music drops to this share of its volume while the voice speaks
URL = "https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=mp3_44100_128"
MUSIC = "https://api.elevenlabs.io/v1/music?output_format=mp3_48000_192"
MAX_SPEED = 1.1        # a larger change is easy to hear
CAPTION = 84           # characters in one caption, shown on two lines
TRIM = "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse"


def setting(name):
    found = re.search(rf"^{name}=(.*)$", (ROOT / ".env").read_text(), re.M) if (ROOT / ".env").exists() else None
    return os.getenv(name) or (found[1].strip().strip("\"'") if found else "")


def send(url, body, path):
    request = urllib.request.Request(url, json.dumps(body).encode(), {"xi-api-key": setting("ELEVENLABS_API_KEY"), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=600) as response:
            path.write_bytes(response.read())
    except urllib.error.HTTPError as error:
        raise SystemExit(f"ElevenLabs answered {error.code}: {error.read().decode(errors='replace')[:600]}")


def ask_elevenlabs(text, path):
    voice = setting("ELEVENLABS_VOICE_ID")
    if not setting("ELEVENLABS_API_KEY") or not voice:
        raise SystemExit(f"{path.name} is missing. Put ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID in .env, or save the clip in video/clips.")
    send(URL.format(voice=voice), {"text": text, "model_id": setting("ELEVENLABS_MODEL") or "eleven_multilingual_v2",
                                   "voice_settings": {"stability": 0.6, "similarity_boost": 0.75}}, path)


def whole_script():
    """Every spoken clip with its time in the joined film, its sound file, and the height of its caption.
    Each half has its own text at the bottom edge, so the captions sit just above it."""
    halves = (("script.json", CLIPS, "a", OPENING, 74), ("solution.json", CLIPS / "solution", "b", OPENING + PROBLEM, 86))
    return [{**c, "start": round(c["start"] + shift, 2), "source": folder / f"{c['clip']}.mp3", "id": part + c["clip"], "height": height}
            for name, folder, part, shift, height in halves for c in json.loads((VIDEO / name).read_text())]


def ducking(script, lengths):
    """The volume of the music over time. It falls before the voice starts and rises again in longer pauses."""
    spans = []
    for c, length in zip(script, lengths):
        if spans and c["start"] - spans[-1][1] < 3:
            spans[-1][1] = c["start"] + length
        else:
            spans.append([c["start"], c["start"] + length])
    voice = "+".join(f"min(clip((t-{a - .8:.2f})/.8,0,1),clip(({b + 1.2:.2f}-t)/1.2,0,1))" for a, b in spans)
    return f"1-{1 - DUCK}*min(1,{voice})"


def run(*args):
    done = subprocess.run([str(a) for a in args], capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(f"{args[0]} failed: {done.stderr[-800:]}")
    return done.stdout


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
    script, draft = whole_script(), "--draft" in sys.argv
    if "--check" in sys.argv:
        print(f"{len(script)} clips, {sum(len(c['text'].split()) for c in script)} words, {sum(len(c['text']) for c in script)} characters")
        return
    (OUT / "voice").mkdir(parents=True, exist_ok=True)
    lengths, factors, late = [], [], []
    for c in script:
        source = OUT / "voice" / f"{c['id']}.aiff" if draft else c["source"]
        if draft:
            run("say", "-r", "165", "-o", source, c["text"])
        elif not source.exists():
            source.parent.mkdir(parents=True, exist_ok=True)
            ask_elevenlabs(c["text"], source)
        clean = OUT / "voice" / f"{c['id']}.wav"
        run("ffmpeg", "-v", "error", "-y", "-i", source, "-af", TRIM, "-ar", "48000", "-ac", "1", clean)
        length, factor = seconds(clean), speed(seconds(clean), c["room"])
        print(f"{c['id']}  {length:5.2f} s of {c['room']} s" + ("" if factor == 1 else "  too long" if factor is None else f"  played {factor} times faster"))
        late += [c["id"]] if factor is None else []
        factors.append(factor)
        lengths.append(length / (factor or 1))
    if late:
        raise SystemExit(f"Generate these clips again with a faster voice: {', '.join(late)}")
    music = CLIPS / "music.mp3"
    if not draft and not music.exists():
        send(MUSIC, {"composition_plan": json.loads((VIDEO / "music.json").read_text()), "model_id": "music_v2_5"}, music)
    pieces = [WORK / "opening.mp4", BLENDER, WORK / "silent.mp4"]
    total = sum(map(seconds, pieces))
    n = len(script)
    steps = [f"[{i}]setsar=1,format=yuv420p[p{i}]" for i in (0, 2)] + [f"[1]setsar=1,format=yuv420p,fade=out:st={PROBLEM - .5}:d=0.5:color=0x0b141e[p1]", "[p0][p1][p2]concat=n=3:v=1:a=0[picture]"]
    steps += [f"[{i + 3}]atempo={f},adelay={round(c['start'] * 1000)}[a{i}]" for i, (c, f) in enumerate(zip(script, factors))]
    steps += ["".join(f"[a{i}]" for i in range(n)) + f"amix=inputs={n}:normalize=0,apad=whole_dur={total},loudnorm=I=-16.5:TP=-2:LRA=11,aresample=48000,aformat=channel_layouts=stereo[voice]"]
    if draft:
        steps += ["[voice]anull[sound]"]
    else:
        steps += [f"[{n + 3}]loudnorm=I=-19:TP=-3:LRA=11,aresample=48000,aformat=channel_layouts=stereo,volume='{ducking(script, lengths)}':eval=frame,afade=in:d=0.4,afade=out:st={total - 3.5:.2f}:d=3.5,apad=whole_dur={total}[music]",
                  "[voice][music]amix=inputs=2:normalize=0,volume=1.6dB,alimiter=limit=0.84:level=false[sound]"]
    result = OUT / ("draft.mp4" if draft else "film.mp4")
    inputs = [x for f in [*pieces, *(OUT / "voice" / f"{c['id']}.wav" for c in script), *([] if draft else [music])] for x in ("-i", f)]
    run("ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(steps), "-map", "[picture]", "-map", "[sound]", "-c:v", "libx264", "-crf", "20", "-preset", "slow",
        "-c:a", "aac", "-b:a", "192k", "-t", total, "-movflags", "+faststart", result)
    shown = [(a, b, t, c["height"]) for c, length in zip(script, lengths) for a, b, t in cues([c], [length])]
    (OUT / "captions.vtt").write_text("WEBVTT\n\n" + "\n".join(f"{stamp(a, '.')} --> {stamp(b, '.')} line:{h}%\n{t}\n" for a, b, t, h in shown))
    (OUT / "captions.srt").write_text("\n".join(f"{i}\n{stamp(a, ',')} --> {stamp(b, ',')}\n{t}\n" for i, (a, b, t, _) in enumerate(shown, 1)))
    print(f"Saved {result.relative_to(ROOT)}, {seconds(result):.1f} seconds")


if __name__ == "__main__":
    main()
