# Gate 9 report: the film

Date: 2026-12-27. The checks are in reports/gate9.json. **The film is one piece of 234.9 seconds with voice, music and captions. No person had listened to it when this report was written.**

| Part | Time | Pictures | Visible label |
|---|---|---|---|
| Opening | 0:00 to 0:05 | The first picture of the Blender half, with music only | "Illustrative data" |
| The problem | 0:05 to 2:05 | Manisha's Blender film with invented sample data | "Illustrative data" |
| What was built | 2:05 to 3:55 | Real flights, the real demo, measured results and four AI illustrations | The source, or "Illustration made with AI" |

## How the second half was made
1. video/film.py draws each frame from the data files of the demo. No result on the screen is typed by hand.
2. The app scene uses pictures of the real demo while the clock moves and one swap is switched on. The mouse pointer is drawn.
3. Higgsfield made four illustration shots from the prompts in video/shots.json. No person's face, company logo or real place is shown.

## Voice and music
1. ElevenLabs read both scripts with one of its own voices. No voice was cloned.
2. ElevenLabs also made the music from the plan in video/music.json. The music gets quieter while the voice speaks.
3. The loudness is -16.1 LUFS and the highest peak is -1.5 dBFS.

## Checks
1. A speech to text check compared the spoken words with the scripts. Every word matched, except one "this" that was heard as "the".
2. The same check found no words in the music.
3. Tests compare each spoken result with the result files.
4. Frames of the joined film were viewed every ten seconds, and more often at both joins.

## What went wrong on the way
1. The first music had a voice in it that spoke the written instructions. The speech check found it. The music was made again without that text.
2. The first version was two separate films without music. Manisha asked for one film.
3. A card first described the simple rule wrongly. The code of the rule corrected it.
4. One illustration showed a world map. It was made again with the United States.

## Cost
Higgsfield's listed prices give about $3.75 for five stills and 36 seconds of video. The actual charges of Higgsfield and ElevenLabs were not looked up.

## Limits
Film text says "about two and a half percent". The exact figure, 2.45 percent, is on the screen.
