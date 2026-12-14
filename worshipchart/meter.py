"""Musically explicit meters: cells are not necessarily quarter-note beats.
For compound 6/8, 9/8, 12/8, BPM denotes dotted-quarter pulses; grid cells are eighths.
For 2/2 BPM denotes half notes, for 7/8 BPM denotes eighths (no implied grouping).
"""
from fractions import Fraction

METERS = {
    '2/4': {'numerator': 2, 'denominator': 4, 'unit': 'quarter note', 'cells_per_pulse': 1},
    '3/4': {'numerator': 3, 'denominator': 4, 'unit': 'quarter note', 'cells_per_pulse': 1},
    '4/4': {'numerator': 4, 'denominator': 4, 'unit': 'quarter note', 'cells_per_pulse': 1},
    '5/4': {'numerator': 5, 'denominator': 4, 'unit': 'quarter note', 'cells_per_pulse': 1},
    '2/2': {'numerator': 2, 'denominator': 2, 'unit': 'half note', 'cells_per_pulse': 1},
    '6/8': {'numerator': 6, 'denominator': 8, 'unit': 'eighth note', 'cells_per_pulse': 3},
    '9/8': {'numerator': 9, 'denominator': 8, 'unit': 'eighth note', 'cells_per_pulse': 3},
    '12/8': {'numerator': 12, 'denominator': 8, 'unit': 'eighth note', 'cells_per_pulse': 3},
    '7/8': {'numerator': 7, 'denominator': 8, 'unit': 'eighth note', 'cells_per_pulse': 1},
}

def get_meter(value):
    if value is None: value='4/4'
    if isinstance(value, int): value=f'{value}/4' # legacy chart format
    value=str(value)
    if value not in METERS: raise ValueError(f'Unsupported time signature: {value}')
    return value, METERS[value]

def chart_meter(chart):
    return get_meter(chart.get('time_signature', f"{chart.get('beats_per_bar',4)}/4"))

def grid_seconds(bpm, meter):
    _, info=get_meter(meter)
    return 60.0 / float(bpm) / info['cells_per_pulse']

def beat_unit_label(meter):
    _, info=get_meter(meter)
    return info['unit']
