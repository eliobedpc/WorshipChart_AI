"""Measure-aware chord durations and editable lyric/word anchors.

Duration units are grid cells: quarter notes in N/4, eighths in N/8, half notes in 2/2.
"""
import re
from .meter import chart_meter


def measures(chart):
    time_signature, meter_info = chart_meter(chart)
    meter = meter_info['numerator']
    grouped = {}
    for beat in chart['beats']:
        grouped.setdefault(int(beat['bar']), []).append(beat)
    result = []
    for bar_no in sorted(grouped):
        beats = sorted(grouped[bar_no], key=lambda b: int(b['beat']))
        if len(beats) > meter or any(int(b['beat']) != i + 1 for i, b in enumerate(beats)):
            raise ValueError('Bar has missing or duplicate beats')
        changes = []
        for b in beats:
            value = b['chord']
            if not changes or changes[-1]['chord'] != value:
                changes.append({'chord': value, 'number': b.get('number', '?'),
                                'start_beat': int(b['beat']), 'duration_beats': 1})
            else:
                changes[-1]['duration_beats'] += 1
        result.append({'bar':bar_no, 'meter_beats':meter, 'beats_present':len(beats), 'time_signature':time_signature, 'unit':meter_info['unit'],
                       'changes':changes, 'section': next((b.get('section') for b in beats if b.get('section')), '')})
    return result


def measure_text(chart, mode='chords'):
    """Explicit beats solve ambiguities inherent in just | C Am | notation."""
    lines = []
    for bar in measures(chart):
        pieces = []
        for c in bar['changes']:
            name = c['number'] if mode == 'nashville' else c['chord']
            first = c['start_beat']; last = first + c['duration_beats'] - 1
            pieces.append(f'{name} ({first}-{last})' if first != last else f'{name} ({first})')
        lines.append(f"{bar['bar']:>3}: | " + '  '.join(pieces) + ' |')
    return '\n'.join(lines)


def words_of(text):
    return list(re.finditer(r'\S+', text))


def chordpro(chart, mode='chords'):
    """Place chords immediately before selected words; no fake AI alignment.

    lyrics entries: {bar: int, text: str, anchors: [{beat:int, word_index:int}]}.
    Every chord change must have an anchor in a lyric bar to include it; unanchored
    changes are preserved in a preceding comment, not silently discarded.
    """
    lines = [f"{{title: {str(chart.get('title','Untitled')).replace('}', '')}}}",
             f"{{key: {chart['key']}}}", f"{{tempo: {chart['bpm']}}}",
             f"{{time: {chart_meter(chart)[0]}}}", '']
    lyrics = {int(x['bar']): x for x in chart.get('lyrics', [])}
    for bar in measures(chart):
        item = lyrics.get(bar['bar'], {})
        text = item.get('text', '').strip()
        changes = bar['changes']
        if bar['section']:
            lines.append('{comment: ' + bar['section'].replace('}', '') + '}')
        if not text:
            lines.append('{comment: Bar '+str(bar['bar'])+' | '+
                         ' '.join(f"{(c['number'] if mode == 'nashville' else c['chord'])}@{c['start_beat']}" for c in changes)+' }')
            continue
        matches = words_of(text)
        anchors = {int(a['beat']): int(a['word_index']) for a in item.get('anchors', [])}
        insertions = {}
        unplaced = []
        for change in changes:
            name = change['number'] if mode == 'nashville' else change['chord']
            index = anchors.get(change['start_beat'])
            if index is None or index < 0 or index >= len(matches):
                unplaced.append(f"{name}@{change['start_beat']}")
            else:
                at = matches[index].start()
                insertions.setdefault(at, []).append('['+name+']')
        if unplaced:
            lines.append('{comment: Unaligned bar '+str(bar['bar'])+': '+', '.join(unplaced)+' }')
        for at in sorted(insertions, reverse=True):
            text = text[:at]+''.join(insertions[at])+text[at:]
        lines.append(text)
    return '\n'.join(lines)+'\n'
