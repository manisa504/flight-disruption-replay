# Gate 9 report: two films

Date: 2026-12-27. The checks are in reports/gate9.json. **Both films are finished and are in the story page. No person has listened to them yet.**

| | Film one: the problem | Film two: what was built |
|---|---|---|
| Length | 120.0 seconds | 109.9 seconds |
| Pictures | Manisha's Blender film with invented sample data | Real flights, the real demo, measured results and four AI illustrations |
| Visible label | "Illustrative data" | "Illustration made with AI" on the four illustrations, and the source on the other scenes |
| Loudness | -16.8 LUFS | -16.6 LUFS |

## How the second film was made
1. video/film.py draws each frame from the data files of the demo. No result on the screen is typed by hand.
2. The app scene uses pictures of the real demo while the clock moves and one swap is switched on. The mouse pointer is drawn.
3. Higgsfield made four illustration shots from the prompts in video/shots.json. No person's face, company logo or real place is shown.
4. ElevenLabs read both scripts with one of its own voices. No voice was cloned.

## Checks
1. A speech to text check compared the spoken words with the scripts. Every word matched, except one "this" that was heard as "the".
2. Tests compare each spoken result in film two with the result files.
3. 24 frames of film two were viewed, one every five seconds. Frames of film one were viewed as well.

## What went wrong on the way
1. A card first described the simple rule wrongly. The code of the rule corrected it.
2. The camera first pointed at the wrong part of the app.
3. One illustration showed a world map. It was made again with the United States.

## Cost
Higgsfield's listed prices give about $3.75 for five stills and 36 seconds of video. ElevenLabs read 2,789 characters. The actual charges were not looked up.

## Limits
1. The second film is ten seconds shorter than two minutes.
2. Film two says "about two and a half percent". The exact figure, 2.45 percent, is on the screen.
