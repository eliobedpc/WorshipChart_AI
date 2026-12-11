"""Optional LV-Chordia adapter; installed only on Linux workstation.

Source: https://github.com/openmirlab/lv-chordia
"""
from .registry import validate_segments


def recognize(path):
    try:
        from lv_chordia.chord_recognition import chord_recognition
    except ImportError as exc:
        raise RuntimeError(
            'LV-Chordia not installed. Run: pip install "lv-chordia @ git+https://github.com/openmirlab/lv-chordia.git"'
        ) from exc
    rows = chord_recognition(audio_path=str(path), chord_dict_name="submission")
    return validate_segments(rows)
