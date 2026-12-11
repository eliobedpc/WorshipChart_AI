"""Import a model's existing time-aligned JSON result for fair comparisons.

ChordMini does not expose the same stable import API as lv-chordia. This
adapter accepts a user-exported result from a separately installed backend.
No shell commands are run and no third-party checkpoint is bundled.
"""
import json
from pathlib import Path
from .registry import validate_segments


def recognize(path):
    obj=json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(obj, dict):
        obj=obj.get("segments", obj.get("chords", []))
    if not isinstance(obj, list):
        raise ValueError("JSON must be a list of time-aligned chord segments")
    return validate_segments(obj)
