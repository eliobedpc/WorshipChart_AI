import io, json, os, tempfile, uuid
from pathlib import Path
from flask import Flask, request, jsonify, render_template, Response
from werkzeug.utils import secure_filename
from worshipchart.audio import extract, predict, smooth, estimate_key, to_beats
from worshipchart.charts import rendered, export_text, export_csv, validate_chart

ROOT=Path(__file__).resolve().parent
app=Flask(__name__)
app.config['MAX_CONTENT_LENGTH']=60*1024*1024
DATA=ROOT/'data'; DATA.mkdir(exist_ok=True)
ALLOWED={'.wav','.mp3','.flac','.ogg','.m4a'}

def err(msg,code=400):return jsonify({'error':str(msg)}),code

@app.get('/')
def index():return render_template('index.html')

@app.post('/api/analyze')
def analyze():
    f=request.files.get('audio')
    if not f or not f.filename:return err('Choose an audio file')
    ext=Path(secure_filename(f.filename)).suffix.lower()
    if ext not in ALLOWED:return err('Unsupported audio file type')
    try:
        bpm=request.form.get('bpm','').strip()
        meter=int(request.form.get('meter','4'))
        with tempfile.NamedTemporaryFile(suffix=ext,delete=True) as tmp:
            f.save(tmp);tmp.flush()
            analysis=extract(tmp.name,float(bpm) if bpm else None,meter)
        model=None
        model_path=ROOT/'models'/'chord_model.joblib'
        if model_path.exists():
            # Only load the model generated locally by your own trusted train.py.
            import joblib
            model=joblib.load(model_path)
        labels,conf=predict(analysis['features'],model)
        labels=smooth(labels)
        key=estimate_key(analysis['features'])
        uid=uuid.uuid4().hex
        chart={'id':uid,'title':Path(f.filename).stem[:100], 'key':key,'bpm':analysis['bpm'], 'beats_per_bar':meter,'duration':analysis['duration'], 'beats':to_beats(analysis,labels,conf),'method':'trained' if model is not None else 'chroma-template'}
        (DATA/f'{uid}.json').write_text(json.dumps(chart,indent=2))
        return jsonify(rendered(chart))
    except Exception as e:
        return err(f'Could not analyze audio: {e}')

@app.post('/api/save')
def save():
    try:
        chart=validate_chart(request.get_json(force=True))
        id=chart.get('id','')
        if not isinstance(id,str) or len(id)!=32 or not all(c in '0123456789abcdef' for c in id):return err('Invalid chart ID')
        (DATA/f'{id}.json').write_text(json.dumps({k:v for k,v in chart.items() if k not in ('number',)},indent=2))
        return jsonify({'ok':True})
    except Exception as e:return err(str(e))

@app.get('/api/chart/<chart_id>')
def load_chart(chart_id):
    if len(chart_id)!=32 or not all(c in '0123456789abcdef' for c in chart_id):return err('Invalid ID')
    p=DATA/f'{chart_id}.json'
    if not p.exists():return err('Not found',404)
    return jsonify(rendered(json.loads(p.read_text())))

@app.post('/api/export/<format>')
def export(format):
    try:
        p=validate_chart(request.get_json(force=True))
        if format=='json':text=json.dumps(rendered(p),indent=2);mime='application/json';ext='json'
        elif format=='csv':text=export_csv(p);mime='text/csv';ext='csv'
        elif format in ('chords','nashville'):text=export_text(p,format);mime='text/plain';ext='txt'
        else:return err('Unknown export format')
        return Response(text,mimetype=mime,headers={'Content-Disposition':f'attachment; filename="worshipchart.{ext}"'})
    except Exception as e:return err(str(e))

@app.get('/api/health')
def health():return jsonify({'ok':True,'service':'WorshipChart AI','version':'0.1.0'})

@app.errorhandler(413)
def too_large(e):return err('File exceeds 60 MB maximum',413)

if __name__=='__main__':
    app.run(host='127.0.0.1',port=int(os.getenv('PORT','5000')),debug=False)
