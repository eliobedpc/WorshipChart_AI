import json
from pathlib import Path
import pytest
from scripts.add_training_song import prepare

def test_add_training_song(tmp_path):
    original=Path(__file__).resolve().parents[1]/'examples'/'sample_chart.json'
    audio=tmp_path/'test.wav'; audio.write_bytes(b'test audio')
    dataset=tmp_path/'annotations'
    result=prepare('song-001',audio,original,dataset)
    entries=json.loads(result.read_text())
    assert entries[0]['song_id']=='song-001'
    assert (dataset/'song-001'/'chart.json').exists()
    assert (dataset/'song-001'/'audio.wav').exists()
    with pytest.raises(ValueError):
        prepare('song-001',audio,original,dataset)

def test_invalid_song_id(tmp_path):
    with pytest.raises(ValueError):
        prepare('../escape',tmp_path/'missing.wav',tmp_path/'missing.json',tmp_path)
