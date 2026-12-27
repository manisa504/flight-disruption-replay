# Brief for the brag skill: Disruption Replay

Note from 2026-12-26: the first video is now a generic two minute Blender film. Gate 9 in specs/tasks.md replaces the length and picture rules below. The rules on logos, voice, captions and invented numbers still apply.

Note from 2026-12-27: the film is now one piece of 3:55 with music. Its second half shows what was built. video/film.py makes that half from the demo data, and video/shots.py makes its four illustrations.

Use the installed brag skill with this brief. If the skill is not installed, follow this brief directly with Playwright and ffmpeg.

1. Length: 55 to 62 seconds, 1920 by 1080, 30 frames per second, MP4 with H.264 and AAC.
2. Narration: run "python video/narrate.py". It reads video/script.json, fills numbers from reports/facts.json, and writes one MP3 for each scene, captions.srt and timing.json.
3. Pictures: record the live Vercel demo with Playwright. Use the diagram exports for the system scene.
4. Match each scene to its length in timing.json.
5. Burn in captions, and also save captions.srt.
6. Set loudness to minus 16 LUFS with ffmpeg.
7. Use no company logos, stock footage or invented numbers.
8. Use a voice that Manisha has the right to use. Do not clone any voice.
9. View frames at 5, 20, 35, 50 and 58 seconds and fix unreadable text.
10. Save video/out/replay.mp4 and a poster image, then copy both to site.
