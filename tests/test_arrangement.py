import json
from pathlib import Path
import pytest
from worshipchart.charts import rendered, export_text
from worshipchart.arrangement import measures, chordpro

FIXTURE = Path(__file__).resolve().parents[1] / 'examples' / 'sample_chart.json'

def sample():
    return json.loads(FIXTURE.read_text())

def test_full_bar_is_one_chord_four_beats():
    bar = measures(rendered(sample()))[0]
    assert bar['changes'] == [{'chord': 'G','number':'1','start_beat':1,'duration_beats':4}]

def test_two_two_split_and_number_export():
    d = sample()
    for b in d['beats'][2:4]: b['chord'] = 'Am'
    x = rendered(d)
    assert [(c['chord'],c['duration_beats']) for c in measures(x)[0]['changes']] == [('G',2),('Am',2)]
    assert 'G (1-2)' in export_text(d)
    assert '2m (3-4)' in export_text(d, 'nashville')

def test_chordpro_word_alignment():
    d = sample()
    for b in d['beats'][2:4]: b['chord'] = 'Am'
    d['lyrics'] = [{'bar':1,'text':'Dios eres fiel para siempre','anchors':[{'beat':1,'word_index':0},{'beat':3,'word_index':3}]}]
    text = chordpro(rendered(d))
    assert '[G]Dios eres fiel [Am]para siempre' in text
    assert 'Bar 2 |' in text

def test_unaligned_chord_is_not_silently_moved():
    d=sample();d['lyrics']=[{'bar':1,'text':'Dios es fiel','anchors':[]}]
    assert 'Unaligned bar 1: G@1' in chordpro(rendered(d))

def test_bad_lyrics_are_rejected():
    d=sample();d['lyrics']=[{'bar':1,'text':'x','anchors':[{'beat':'1','word_index':0}]}]
    with pytest.raises(ValueError): rendered(d)
