import json
import pytest
from worshipchart.models.registry import normalize_chord, validate_segments, align_to_beats
from worshipchart.models.external_json import recognize
from scripts.compare_models import score


def test_harte_conversion():
    assert normalize_chord('G:maj')=='G'
    assert normalize_chord('A:min')=='Am'
    assert normalize_chord('D:min7')=='Dm7'
    assert normalize_chord('N')=='N'
    assert normalize_chord('C:(1,3,5)')=='?'


def test_alignment():
    segs=validate_segments([{'start_time':0,'end_time':1,'chord':'G:maj'},
                            {'start_time':1,'end_time':2,'chord':'D:maj'}])
    cells=[{'start':0,'end':.8,'chord':'N','score':0},
           {'start':.8,'end':1.8,'chord':'N','score':0}]
    assert [x['chord'] for x in align_to_beats(segs,cells)]==['G','D']


def test_no_overlaps():
    with pytest.raises(ValueError):
        validate_segments([{'start':0,'end':2,'chord':'G'},
                           {'start':1,'end':3,'chord':'C'}])


def test_external_json_comparison(tmp_path):
    f=tmp_path/'chordmini.json'
    f.write_text(json.dumps([{'start':0,'end':2,'chord':'C:maj'}]))
    ref=recognize(f)
    assert score(ref,ref)==1
