import pytest
from worshipchart.theory import romanless_number,transpose,transpose_key
from worshipchart.charts import rendered,export_text

def test_nashville_major():
    assert romanless_number('G','G major')=='1'
    assert romanless_number('D/F#','G major')=='5/7'
    assert romanless_number('Em7','G major')=='6m7'
    assert romanless_number('Cadd9','G major')=='4add9'
    assert romanless_number('Bb','G major')=='b3'
def test_minor_mode():
    assert romanless_number('Am','A minor')=='1m'
    assert romanless_number('F','A minor')=='b6'
def test_transpose():
    assert transpose('D/F#',2)=='E/G#'
    assert transpose_key('G major',2)=='A major'
def test_chart_export():
    p={'title':'Test','key':'G major','bpm':72,'beats_per_bar':4,'beats':[{'bar':1,'beat':i+1,'start':i,'end':i+1,'chord':c,'score':.8,'section':'Verse' if i==0 else ''} for i,c in enumerate(['G','D/F#','Em7','Cadd9'])]}
    assert [r['number'] for r in rendered(p)['beats']]==['1','5/7','6m7','4add9']
    assert '5/7' in export_text(p,'nashville')
    assert rendered(p,2)['key']=='A major'
def test_invalid_chord():
    with pytest.raises(ValueError): romanless_number('Random','G major')
