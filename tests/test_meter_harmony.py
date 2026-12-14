import json
from pathlib import Path
import pytest
from worshipchart.meter import get_meter, grid_seconds
from worshipchart.harmony import key_guide, key_names
from worshipchart.arrangement import measures, chordpro
from worshipchart.charts import rendered, export_text

@pytest.mark.parametrize('meter,units',[('4/4',4),('2/4',2),('3/4',3),('6/8',6),('9/8',9),('12/8',12),('7/8',7),('2/2',2),('5/4',5)])
def test_supported_meters(meter,units):
    assert get_meter(meter)[1]['numerator']==units

def test_compound_pulse_and_grid():
    assert grid_seconds(60,'6/8')==pytest.approx(1/3)
    assert grid_seconds(60,'4/4')==pytest.approx(1)
    assert grid_seconds(60,'2/2')==pytest.approx(1)

def test_six_eight_measure_durations_and_chordpro():
    p={'title':'Test','key':'G major','time_signature':'6/8','beats_per_bar':6,'bpm':60,'beats':[]}
    for i,ch in enumerate(['G','G','G','D','D','D']):
        p['beats'].append({'bar':1,'beat':i+1,'start':i/3,'end':(i+1)/3,'chord':ch,'score':.9,'section':''})
    r=rendered(p)
    assert [c['duration_beats'] for c in measures(r)[0]['changes']]==[3,3]
    assert 'Meter: 6/8' in export_text(p)
    assert '{time: 6/8}' in chordpro(r)

def test_key_guides():
    g=key_guide('G major')
    assert [c['chord'] for c in g['diatonic']]==['G','Am','Bm','C','D','Em','F#dim']
    assert g['signature']==1
    assert g['progressions'][0]['chords']==['G','D','Em','C']
    assert key_guide('Bb major')['scale']==['Bb','C','D','Eb','F','G','A']
    assert [c['chord'] for c in key_guide('A minor')['diatonic']]==['Am','Bdim','C','Dm','Em','F','G']
    assert len(key_names())>=24

def test_outside_key_not_disallowed():
    p={'key':'G major','time_signature':'2/4','bpm':100,'beats':[{'bar':1,'beat':i+1,'start':i,'end':i+1,'chord':'Bb','score':.5,'section':''} for i in range(2)]}
    assert rendered(p)['beats'][0]['number']=='b3'

def test_unknown_meter_rejected():
    with pytest.raises(ValueError):get_meter('13/17')
