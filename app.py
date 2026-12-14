"""WorshipChart AI Flask app. Free-tier demo by default; CPU audio is opt-in."""
import hmac
import json
import os
import tempfile
import uuid
from pathlib import Path
from urllib.parse import urlparse

from flask import Flask, Response, jsonify, render_template, request
from dotenv import load_dotenv
from werkzeug.utils import secure_filename

from storage import init_storage, persistent, read_chart, write_chart
from worshipchart.charts import rendered, export_text, export_csv, validate_chart
from worshipchart.arrangement import measures, chordpro
from worshipchart.meter import get_meter
from worshipchart.harmony import key_guide, key_names
from worshipchart.printchart import print_chart

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env", override=False)
app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = int(os.getenv('MAX_UPLOAD_MB', '20')) * 1024 * 1024
ALLOWED = {'.wav', '.mp3', '.flac', '.ogg', '.m4a'}
AUDIO_ENABLED = os.environ.get('ENABLE_AUDIO_ANALYSIS', 'false').lower() == 'true'
USERNAME = os.getenv('APP_USERNAME', '')
PASSWORD = os.getenv('APP_PASSWORD', '')


def err(message, code=400):
    return jsonify({'error': str(message)}), code


@app.before_request
def authenticate():
    if request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
        origin = request.headers.get('Origin')
        if origin and urlparse(origin).netloc != request.host:
            return err('Cross-origin writes are not allowed', 403)
        if request.headers.get('Sec-Fetch-Site') == 'cross-site':
            return err('Cross-site requests are not allowed', 403)
    if request.path == '/api/health':
        return None
    if not USERNAME or not PASSWORD:
        return err('Configure APP_USERNAME and APP_PASSWORD first', 503)
    auth = request.authorization
    if (not auth or not hmac.compare_digest(auth.username or '', USERNAME)
            or not hmac.compare_digest(auth.password or '', PASSWORD)):
        return Response('Authentication required', 401, {'WWW-Authenticate': 'Basic realm="WorshipChart AI"'})
    return None


@app.after_request
def security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Referrer-Policy'] = 'no-referrer'
    response.headers['Cache-Control'] = 'no-store'
    response.headers['Content-Security-Policy'] = (
        "default-src 'self'; script-src 'self'; style-src 'self'; "
        "img-src 'self' data:; object-src 'none'; base-uri 'self'; form-action 'self'"
    )
    return response


@app.get('/')
def index():
    return render_template('index.html')


@app.get('/api/config')
def config():
    return jsonify({'audio_enabled': AUDIO_ENABLED, 'persistent': persistent(),
                    'max_upload_mb': app.config['MAX_CONTENT_LENGTH'] // (1024 * 1024), 'backends': ['baseline', 'trained', 'lv_chordia']})


@app.get('/api/theory/keys')
def theory_keys():
    return jsonify({'keys': key_names()})

@app.get('/api/theory/key-guide')
def theory_guide():
    try:
        return jsonify(key_guide(request.args.get('key', 'G major')))
    except ValueError as exc:
        return err(str(exc))

@app.post('/api/demo')
def demo():
    demo_chart = json.loads((ROOT / 'examples' / 'sample_chart.json').read_text())
    demo_chart['id'] = uuid.uuid4().hex
    demo_chart['method'] = 'demo-manual-example'
    write_chart(demo_chart)
    return jsonify(rendered(demo_chart))


@app.post('/api/analyze')
def analyze():
    if not AUDIO_ENABLED:
        return err('Audio analysis is disabled on this deployment. Use the demo chart or enable the paid CPU processing mode.', 503)
    file = request.files.get('audio')
    if not file or not file.filename:
        return err('Choose an audio file')
    ext = Path(secure_filename(file.filename)).suffix.lower()
    if ext not in ALLOWED:
        return err('Unsupported audio file type')
    try:
        # Avoid importing heavy libraries on low-memory preview instances.
        from worshipchart.audio import extract, predict, smooth, estimate_key, to_beats
        backend = request.form.get('backend', 'baseline')
        from worshipchart.models.registry import ALLOWED_BACKENDS, align_to_beats
        if backend not in ALLOWED_BACKENDS:
            return err('Unknown model backend')
        tempo_text = request.form.get('bpm', '').strip()
        meter, meter_info = get_meter(request.form.get('meter', '4/4'))
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / ('input' + ext)
            file.save(path)
            analysis = extract(path, float(tempo_text) if tempo_text else None, meter,
                               max_duration=int(os.getenv('MAX_AUDIO_SECONDS', '180')))
            if backend == 'lv_chordia':
                from worshipchart.models.lv_chordia import recognize
                try:
                    segments = recognize(path)
                except RuntimeError as exc:
                    return err(str(exc), 422)
        # The beat grid remains based on BPM and starts at t=0; phase is not yet verified.
        model = None
        if backend == 'trained':
            model_path = Path(os.getenv('CHORD_MODEL_PATH', str(ROOT / 'models' / 'chord_model.joblib')))
            if not model_path.exists():
                return err('No trained model found. Train locally first or use the baseline.', 422)
            import joblib
            model = joblib.load(model_path)  # ONLY load self-generated, trusted local weights
        if backend == 'lv_chordia':
            # LV-Chordia returns time segments, which we align to the existing beat grid.
            baseline_labels, baseline_scores = predict(analysis['features'])
            beats = to_beats(analysis, smooth(baseline_labels), baseline_scores)
            beats = align_to_beats(segments, beats)
        else:
            labels, scores = predict(analysis['features'], model)
            beats = to_beats(analysis, smooth(labels), scores)
        chart = {
            'id': uuid.uuid4().hex,
            'title': Path(secure_filename(file.filename)).stem[:100],
            'key': estimate_key(analysis['features']),
            'bpm': analysis['bpm'],
            'beats_per_bar': meter_info['numerator'],
            'time_signature': meter,
            'duration': analysis['duration'],
            'beats': beats,
            'method': backend,
            'lyrics': [],
        }
        write_chart(chart)
        return jsonify(rendered(chart))
    except ValueError as exc:
        return err(str(exc))
    except Exception:
        app.logger.exception('Audio analysis error')
        return err('Could not analyze audio. Check file format, duration and application logs.', 500)


@app.post('/api/save')
def save():
    try:
        chart = validate_chart(request.get_json(silent=True))
        chart_id = chart.get('id', '')
        if not valid_id(chart_id):
            return err('Invalid chart ID')
        cleaned = {k: v for k, v in chart.items() if k != 'number'}
        cleaned['beats'] = [{k: v for k, v in beat.items() if k != 'number'} for beat in chart['beats']]
        write_chart(cleaned)
        return jsonify({'ok': True, 'persistent': persistent()})
    except (ValueError, KeyError, TypeError) as exc:
        return err(str(exc))


def valid_id(value):
    return isinstance(value, str) and len(value) == 32 and all(ch in '0123456789abcdef' for ch in value)


@app.get('/api/chart/<chart_id>')
def load_chart(chart_id):
    if not valid_id(chart_id):
        return err('Invalid chart ID')
    data = read_chart(chart_id)
    if data is None:
        return err('Chart not found', 404)
    return jsonify(rendered(data))


@app.post('/api/export/<fmt>')
def export(fmt):
    try:
        chart = validate_chart(request.get_json(silent=True))
        if fmt == 'json':
            body, mime, ext = json.dumps(rendered(chart), indent=2), 'application/json', 'json'
        elif fmt == 'csv':
            body, mime, ext = export_csv(chart), 'text/csv', 'csv'
        elif fmt in ('chordpro', 'chordpro_numbers'):
            body, mime, ext = chordpro(rendered(chart), 'nashville' if fmt == 'chordpro_numbers' else 'chords'), 'text/plain', 'cho'
        elif fmt == 'pdf':
            from worshipchart.pdfchart import render_pdf
            body = render_pdf(print_chart(chart))
            return Response(body, mimetype='application/pdf',
                            headers={'Content-Disposition': 'attachment; filename="worshipchart-lyrics-chords.pdf"'})
        elif fmt in ('chords', 'nashville'):
            body, mime, ext = export_text(chart, fmt), 'text/plain', 'txt'
        else:
            return err('Unknown export format')
        return Response(body, mimetype=mime,
                        headers={'Content-Disposition': f'attachment; filename="worshipchart.{ext}"'})
    except (ValueError, KeyError, TypeError) as exc:
        return err(str(exc))


@app.post('/api/print-preview')
def print_preview():
    try:
        payload = request.form.get('chart', '')
        if not payload or len(payload) > 2000000:
            return err('Missing or oversized chart payload')
        chart = validate_chart(json.loads(payload))
        return render_template('print_chart.html', chart=print_chart(chart))
    except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
        return err(str(exc))


@app.get('/api/health')
def health():
    return jsonify({'ok': True, 'service': 'WorshipChart AI', 'version': '0.7.0'})


@app.errorhandler(413)
def too_large(_exc):
    return err('Audio upload exceeds the configured maximum size', 413)


# No database connection is required at import time; created on first write.
if __name__ == '__main__':
    if not USERNAME or not PASSWORD:
        raise SystemExit('Set APP_USERNAME and APP_PASSWORD before starting')
    init_storage()
    app.run(host='127.0.0.1', port=int(os.getenv('PORT', '5000')), debug=False)
