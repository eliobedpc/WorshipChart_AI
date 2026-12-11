"""Non-destructive check of your local / Render setup."""
import os
from pathlib import Path
from dotenv import load_dotenv

ROOT=Path(__file__).resolve().parents[1]
load_dotenv(ROOT/'.env',override=False)
print('WorshipChart AI local environment')
print('Python project:', ROOT)
for name in ['APP_USERNAME','APP_PASSWORD','ENABLE_AUDIO_ANALYSIS','DATABASE_URL']:
    value=os.environ.get(name,'')
    print(f'{name}:', 'configured' if value else 'not configured')
try:
    import flask
    print('Flask: installed')
except ImportError:
    print('Flask: NOT installed')
try:
    import librosa
    print('librosa: installed (local audio processing available)')
except ImportError:
    print('librosa: NOT installed (Render preview mode is fine)')
model=Path(os.environ.get('CHORD_MODEL_PATH',str(ROOT/'models'/'chord_model.joblib')))
print('Trusted trained model:', 'present' if model.exists() else 'not yet trained')
print('Local annotations:', 'present' if (ROOT/'annotations'/'manifest.json').exists() else 'not yet created')

if __name__=='__main__':
    pass
