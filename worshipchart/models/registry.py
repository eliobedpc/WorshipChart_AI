"""Uniform time-segment format for chord recognition systems.

A segment uses seconds and a chord symbol; scores are optional and do not
represent calibrated probabilities unless a particular backend says so.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional

ALLOWED_BACKENDS = ("baseline", "trained", "lv_chordia")

@dataclass(frozen=True)
class Segment:
    start: float
    end: float
    chord: str
    confidence: Optional[float] = None

    def as_dict(self):
        return {"start": self.start, "end": self.end,
                "chord": self.chord, "confidence": self.confidence}


def normalize_chord(label: str) -> str:
    """Translate common Harte-style chord symbols to chart-editor labels.

    An unknown quality is left intact rather than silently converted to major.
    """
    if not isinstance(label, str):
        raise ValueError("Invalid chord label")
    label = label.strip()
    if label in ("N", "X", "?", ""):
        return "N" if label in ("N", "") else "?"
    if ":" not in label:
        return label
    root, quality = label.split(":", 1)
    quality = quality.replace("min7", "m7").replace("maj7", "maj7")
    qualities = {"maj": "", "min": "m", "7": "7", "min7": "m7",
                 "m7": "m7", "maj7": "maj7", "sus2": "sus2",
                 "sus4": "sus4", "dim": "dim", "aug": "aug"}
    if quality in qualities:
        return root + qualities[quality]
    if quality.startswith("("):
        return "?"  # Preserve uncertain labels as uncertain, not false guesses
    return "?"


def validate_segments(segments):
    output=[]
    for row in segments:
        start = float(row.get("start", row.get("start_time", -1)))
        end = float(row.get("end", row.get("end_time", -1)))
        if not (0 <= start < end):
            raise ValueError("Segment boundaries must increase and be nonnegative")
        output.append(Segment(start,end,normalize_chord(row["chord"]), row.get("confidence")))
    output.sort(key=lambda item: item.start)
    if any(a.end > b.start + 0.05 for a,b in zip(output, output[1:])):
        raise ValueError("Chord segments overlap")
    return output


def align_to_beats(segments, beat_rows):
    """Assign the chord covering the largest duration of each existing beat.

    This does not correct tempo or downbeat phase; a separate tracker is needed.
    """
    for beat in beat_rows:
        s,e = float(beat["start"]), float(beat["end"])
        ranked = sorted(((max(0, min(e,seg.end)-max(s,seg.start)),seg)
                         for seg in segments), key=lambda x:x[0], reverse=True)
        if ranked and ranked[0][0] > 0:
            seg = ranked[0][1]
            beat["chord"] = seg.chord
            beat["score"] = float(seg.confidence) if seg.confidence is not None else 0.0
    return beat_rows
