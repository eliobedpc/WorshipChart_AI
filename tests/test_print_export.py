import copy
import json
from pathlib import Path
from worshipchart.printchart import print_chart
from worshipchart.pdfchart import render_pdf

ROOT=Path(__file__).resolve().parents[1]


def _sample():
    c=json.loads((ROOT/'examples/sample_chart.json').read_text())
    c['lyrics']=[{'bar':1,'text':'Dios eres fiel siempre','anchors':[{'beat':1,'word_index':0}]},
                 {'bar':2,'text':'tu amor permanece','anchors':[]}]
    return c


def test_print_data_has_metadata_and_anchored_chords():
    p=print_chart(_sample())
    assert p['key']=='G major' and p['time_signature']=='4/4' and p['bpm']==72
    assert p['bars'][0]['words'][0]['chords']==['G']
    assert p['bars'][1]['cues'][0]['chord']=='D'


def test_pdf_has_real_header_and_is_valid():
    pdf=render_pdf(print_chart(_sample()))
    assert pdf.startswith(b'%PDF-')
    assert len(pdf)>1500


def test_print_preview_and_pdf_endpoints():
    import pytest
    pytest.importorskip("flask", reason="Flask must be installed to integration-test routes")
    pytest.importorskip("psycopg", reason="PostgreSQL driver required by app import")
    import app as server
    olduser, oldpass=server.USERNAME,server.PASSWORD
    server.USERNAME='tester';server.PASSWORD='secret'
    try:
        client=server.app.test_client()
        import base64
        head={'Authorization':'Basic '+base64.b64encode(b'tester:secret').decode(), 'Origin':'http://localhost'}
        response=client.post('/api/print-preview',data={'chart':json.dumps(_sample())},headers=head)
        assert response.status_code==200
        assert b'Dios' in response.data and b'WorshipChart AI' in response.data
        pdf=client.post('/api/export/pdf',json=_sample(),headers=head)
        assert pdf.status_code==200 and pdf.mimetype=='application/pdf' and pdf.data.startswith(b'%PDF-')
    finally:
        server.USERNAME,server.PASSWORD=olduser,oldpass
