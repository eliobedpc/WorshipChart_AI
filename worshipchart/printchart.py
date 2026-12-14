"""Shared, deterministic musician-first print data for HTML and PDF.

Uses verified chord changes and optional user-selected lyric anchors. No invented
word alignment: any change without an anchor is printed as a visible bar cue.
"""
import re
from .charts import rendered
from .arrangement import measures
from .meter import chart_meter


def print_chart(chart):
    normalized = rendered(chart)
    time_sig, meter = chart_meter(normalized)
    lyrics_by_bar = {int(item['bar']): item for item in normalized.get('lyrics', [])}
    output = []
    for bar in measures(normalized):
        lyric = lyrics_by_bar.get(bar['bar'], {})
        raw = (lyric.get('text') or '').strip()
        tokens = re.findall(r'\S+', raw)
        anchors = {int(a['beat']): int(a['word_index']) for a in lyric.get('anchors', [])}
        word_chords = [[] for _ in tokens]
        cues = []
        for change in bar['changes']:
            chord = change['chord']
            start = change['start_beat']
            duration = change['duration_beats']
            index = anchors.get(start)
            if isinstance(index, int) and 0 <= index < len(tokens):
                word_chords[index].append(chord)
            else:
                cues.append({'chord': chord, 'start': start, 'duration': duration})
        words = [{'word': word, 'chords': word_chords[i]} for i, word in enumerate(tokens)]
        output.append({
            'bar': bar['bar'], 'section': bar['section'],
            'words': words, 'cues': cues,
            'changes': [{'chord': c['chord'], 'start': c['start_beat'],
                         'duration': c['duration_beats']} for c in bar['changes']],
            'is_complete': bar['beats_present'] == bar['meter_beats'],
        })
    return {'title': str(normalized.get('title') or 'Untitled')[:120],
            'key': normalized['key'], 'bpm': normalized.get('bpm', ''),
            'time_signature': time_sig, 'unit': meter['unit'],
            'bars': output}


def cue_text(cue):
    start = cue['start']
    end = start + cue['duration'] - 1
    return f"{cue['chord']} ({start}–{end})" if start != end else f"{cue['chord']} ({start})"
