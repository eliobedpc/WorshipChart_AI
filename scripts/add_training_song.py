"""Prepare a LOCAL supervised song pair: audio + user-corrected beat chart.
Usage:
  python scripts/add_training_song.py --song-id original-001 \
    --audio /path/to/audio.wav --chart /path/to/corrected.json
Files written to annotations/ (ignored by Git). Do not commit copyrighted audio.
"""
import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def prepare(song_id: str, audio: Path, chart: Path, dataset: Path) -> Path:
    if not song_id or not all(c.isalnum() or c in '-_' for c in song_id):
        raise ValueError('Song ID must contain only letters, digits, dash or underscore')
    if not audio.is_file() or not chart.is_file():
        raise ValueError('Audio and chart must both exist')
    if audio.suffix.lower() not in ('.wav','.mp3','.flac','.ogg','.m4a'):
        raise ValueError('Unsupported audio extension')
    data = json.loads(chart.read_text())
    from worshipchart.charts import validate_chart
    validate_chart(data)
    dest = dataset / song_id
    if dest.exists():
        raise ValueError('Song ID already exists; do not overwrite a training example')
    dest.mkdir(parents=True, exist_ok=False)
    target_audio = dest / ('audio' + audio.suffix.lower())
    shutil.copy2(audio, target_audio)
    (dest / 'chart.json').write_text(json.dumps(data, indent=2))
    manifest = dataset / 'manifest.json'
    entries = json.loads(manifest.read_text()) if manifest.exists() else []
    if not isinstance(entries,list):
        raise ValueError('Invalid manifest')
    entries.append({'song_id':song_id,'audio':f'{song_id}/{target_audio.name}', 'chart':f'{song_id}/chart.json'})
    manifest.write_text(json.dumps(entries, indent=2))
    return manifest

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--song-id', required=True)
    parser.add_argument('--audio', type=Path, required=True)
    parser.add_argument('--chart', type=Path, required=True)
    parser.add_argument('--dataset', type=Path, default=ROOT/'annotations')
    a = parser.parse_args()
    path = prepare(a.song_id, a.audio, a.chart, a.dataset)
    print(f'Added {a.song_id}; manifest: {path}')
    print('Important: chart must be reviewed AND aligned to the audio beat grid.')

if __name__ == '__main__':
    main()
