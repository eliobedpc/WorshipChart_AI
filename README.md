# WorshipChart AI · Local MVP v0.1

A local-first educational audio-to-chord-chart prototype oriented toward church worship bands. **This is not a trained deep-learning music transcription model.** Its initial estimator uses harmonic chroma, chord templates and modest beat-level smoothing. The optional `train.py` creates a *first trained* beat-level classifier from corrected charts.

## What works

- Upload audio (WAV/MP3/FLAC/OGG/M4A depending on codecs) in a local Flask app.
- Estimate BPM and key; optionally supply BPM manually and choose 3/4, 4/4 or 6/4 beat counts. (6/4 is not compound 6/8.)
- Compute chroma and a regular beat grid beginning at t=0; label major/minor triads, smooth isolated changes.
- Edit all chord labels and section cues, change the key, preview Nashville numbers.
- Export text chord charts, Nashville charts, CSV beat annotations, and JSON.
- Transpose chart export by a selected number of semitones.
- Save edited charts as local JSON in `data/`.
- Optional local scikit-learn chord classifier, trained from reviewed audio/chart pairs.

## Requirements

- 64-bit Linux, Python 3.11+ recommended, 16 GB RAM; CPU-only supported.
- 20+ GB free disk space recommended for audio/datasets and Python dependencies.
- `ffmpeg` and `libsndfile1` (Ubuntu/Debian package names); 1–10 minute clips, maximum 60 MB upload.
- Uses no external APIs or model downloads. No Ollama required for this specialized task.

## Install (Ubuntu/Debian)

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip ffmpeg libsndfile1
unzip worshipchart_ai_mvp.zip
cd worshipchart_ai
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pytest -q
python app.py
```

Open **http://127.0.0.1:5000** in your browser. Analyze a short recording where you know the chords. For better first tests use a simple original rehearsal track with strong harmonic instruments, fixed tempo, and chord changes on strong beats.

In some environments, package setup may require `sudo apt install python3-dev build-essential` or a suitable system audio codec. `librosa` may cache JIT compilation on first use.

## Local API

- `GET /api/health`
- `POST /api/analyze`: multipart `audio`, optional `bpm`, `meter` (`3`, `4`, `6`)
- `POST /api/save`: JSON chart
- `GET /api/chart/<id>`
- `POST /api/export/chords|nashville|csv|json`: JSON chart body

An example edited JSON chart is in `examples/sample_chart.json`.

## Chart schema (v0.1)

```json
{
  "id": "32-character-hex-id", "title": "Original Demo",
  "key": "G major", "bpm": 72, "beats_per_bar": 4,
  "duration": 120.0, "method": "chroma-template",
  "beats": [
    {"index": 0, "bar": 1, "beat": 1, "start": 0.0, "end": 0.833,
     "chord": "G", "score": 0.83, "section": "Intro"}
  ]
}
```

`score` is cosine-like template similarity, **not** probability or validated confidence. `section` is a manual annotation. Model supports 24 major/minor chords; edited chords can include simple slash bass, `7`, `maj7`, `m7`, `sus2`, `sus4`, `add9`, `dim`, `aug`. `N` = no chord, `?` = unknown. Many chord alterations and enharmonic spellings are not yet supported.

## Training dataset schema

Use only recordings and chart annotations you may lawfully use. Every annotation must use the **same** audio source and BPM-based beat grid that the app uses. Corrections to beat alignment currently require changing the BPM or editing annotations externally. Save reviewed JSON charts. For each annotated song, put audio and chart files under `annotations/` and make a manifest:

`annotations/manifest.json`:

```json
[
  {"song_id":"song-001", "audio":"song-001.wav", "chart":"song-001.json"},
  {"song_id":"song-002", "audio":"song-002.wav", "chart":"song-002.json"},
  {"song_id":"song-003", "audio":"song-003.wav", "chart":"song-003.json"}
]
```

A `song_id` must identify a **composition**, not just the recording. Keep recordings/variations of the same composition in the same evaluation group, to avoid overestimating generalization.

Train:

```bash
python train.py --manifest annotations/manifest.json
```

The script extracts beat-aggregated 12-dimensional chroma features, uses only verified major/minor chord labels, fits standardized multinomial-style logistic regression, and evaluates on songs excluded from training by `GroupShuffleSplit`. It then writes the training-fold model to `models/chord_model.joblib`, which Flask automatically loads on next analysis. **Never load an untrusted `.joblib` file** (pickle-based deserialization can execute code).

The small dataset example in the manifest is a schema illustration, not included real training data. With only 3 songs, evaluation is extremely noisy. Aim for dozens of legally usable, diverse annotated compositions before drawing conclusions. In production, set aside a locked test set and tune only on development data.

## Model architecture now and next

Current baseline: `audio → harmonic separation → 12-bin chroma → per-beat aggregate → major/minor chord-template similarity → one-beat majority smoothing`.

First trained model: `audio → same 12-bin chroma → standardized features → logistic regression (24 chord classes) → smoothing`.

Future research: `audio → CQT/log-mel spectrogram → small CRNN or temporal transformer → root/quality/bass heads → structured temporal decoding → editor`. In 16 GB CPU-only environment, keep sequence lengths/model sizes small. Train a modest CRNN only once the curated dataset justifies it.

## Honest limitations

- Beat **phase** and time signature cannot reliably be inferred here; regular grid assumes the first beat is at 0. Accurate downbeats, syncopations, push/pull tempo, stops, and halftime feel require a better alignment model or a manual editor.
- Key estimation is a statistical guess. Nashville analysis always uses the **user-confirmed key**, not automatic root-relative semantics.
- Initial model detects only 24 major/minor triad classes; seventh chords, slash chords, sus/add chords and modal harmony require editing.
- Does not transcribe lyrics, melodies, bass lines or instrument-specific scores; does not generate MusicXML or PDF yet.
- Does not separate drums/vocals, identify section names automatically, or play uploaded audio in the UI.
- Some audio files fail to decode; convert to standard WAV (PCM) with ffmpeg.
- Local-only: no user login, production rate limiting or hardened isolation. **Do not expose the Flask server to the public internet.** Uploaded audio is temporarily processed and not stored by the app; edited JSON charts are kept locally.

## Evaluation

Use unseen compositions and record: (1) chord exact-match beat accuracy; (2) root-only accuracy; (3) key accuracy; (4) major/minor class precision/recall; (5) chord-change timing error; (6) human correction minutes per recording; (7) correct Nashville output given confirmed key. Compare the trained model against the baseline on the **same held-out songs**. Keep evaluation stratified by recording type and difficulty (full band, acoustic, pad-heavy, multitrack).

## Suggested next milestones

1. True beat/downbeat alignment with a clickable editor synchronized to audio.
2. Richer chord vocabulary and `N` (no chord) classification.
3. Separate root, quality, and bass heads, plus confidence calibration.
4. Nashville style presets, manual sections, repeats, codas, and printable PDF/ChordPro.
5. Better temporal decoding and a model trained on a substantial worship-focused dataset.
