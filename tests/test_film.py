"""Gate 9: the narration fits the film and states no unmeasured number."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "video"))
import narrate  # noqa: E402

SCRIPT = json.loads((ROOT / "video" / "script.json").read_text())
FILM = 120


def test_clips_do_not_overlap_and_end_before_the_film():
    ends = [c["start"] + c["room"] for c in SCRIPT]
    assert len(SCRIPT) == 13 and ends[-1] <= FILM
    assert all(end <= after["start"] for end, after in zip(ends, SCRIPT[1:]))


def test_narration_has_no_measured_number_and_says_demo():
    text = " ".join(c["text"] for c in SCRIPT)
    assert not re.search(r"\d|percent", text)
    assert "sample day" in text and "research demo" in text


def test_a_long_clip_is_sped_up_a_little_or_refused():
    assert narrate.speed(4.0, 5.0) == 1.0
    assert 1.0 < narrate.speed(5.2, 5.0) <= narrate.MAX_SPEED
    assert narrate.speed(7.0, 5.0) is None


def test_captions_cover_every_word_in_order():
    cues = narrate.cues(SCRIPT, [c["room"] - 0.5 for c in SCRIPT])
    assert " ".join(t for _, _, t in cues) == " ".join(c["text"] for c in SCRIPT)
    assert all(a < b for a, b, _ in cues) and all(x[1] <= y[0] + 1e-6 for x, y in zip(cues, cues[1:]))
    assert max(len(t) for _, _, t in cues) <= narrate.CAPTION
