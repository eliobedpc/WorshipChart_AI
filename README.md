# WorshipChart AI 0.5 — Musician-first charts and lyrics

This package upgrades v0.4 without changing the Linux/macOS/Render environment split.

## What is new
- Measure-based bar cards: one clickable tile per beat, with visual duration groups.
- Explicit text export durations: `| Cmaj7 (1-2) Am (3-4) |` in 4/4. Duration refers to beats, not strums.
- Editable per-bar lyric lines and per-chord-change word selectors. Lyrics are MANUAL and not inferred from audio.
- ChordPro `.cho` export for words with aligned chords. Unassigned chords are included as a comment rather than placed at arbitrary words.
- New tests for durations and lyric alignment. Brand logo included.

**Timing caveat:** The underlying v0.4 beat grid is still an approximate constant-tempo grid starting at 0 seconds; it is NOT a downbeat-accurate score. Validate bar phase, meter, pickup, and chord changes by ear before rehearsal. Meter selector treats 6 as 6/4, not 6/8.

## Update an existing repo
Unpack the contents of the `worshipchart_ai/` folder over your repository. Do not overwrite `.env`, training data or `.git`. Activate your existing Python 3.11 virtual environment, install `requirements-dev.txt` if needed, and run `python -m pytest -q` then `python app.py`. Render continues to use lightweight requirements and audio processing is off by default.

## Exports
- **Chords / Nashville:** bar-wise chord ranges with explicit beat counts, including partial final bars.
- **ChordPro (chords or numbers):** lyrics with bracketed chord markers at user-selected word starts, with unaligned chords reported in comments.
- **JSON/CSV:** existing annotations. JSON now includes `lyrics` entries.

## Future AI lyric alignment
Audio sung-word recognition is NOT implemented. First introduce lyrics paste/import, then optional vocal stem extraction and forced alignment with verified words and manual review. Singing, melismas and overlapping vocals degrade ASR accuracy; a user-verified lyric transcript is a better starting point.

# WorshipChart AI v0.4 — Multi-Model Recognition Lab

This updates v0.3 and keeps **one repository** for Linux development/training and Render's lightweight editor.

## What is actually integrated?

- **Librosa chroma baseline:** functional local CPU inference and training data creation.
- **Self-trained chord classifier:** supported when you have locally trained a trusted `models/chord_model.joblib`.
- **LV-Chordia:** wired directly to its published Python `chord_recognition` API, optional install on Linux; requires local model installation and end-to-end testing on your machine.
- **ChordMini:** external JSON adapter + comparison workflow only. ChordMini's separate repo and checkpoint setup are **not** shipped, and this package does not yet invoke its model automatically. Export its time-aligned predictions and compare with the same evaluation tool.
- **Beat This!:** optional experimental Python adapter in `worshipchart/models/beat_tracker.py`. NOT connected to chart measure assignment yet; beat/downbeat ordering must be validated against your installed version. Baseline still uses a regular grid starting at 0 seconds.
- **Render:** only the lightweight Flask preview; heavy dependencies intentionally not deployed on free tier.

## Linux quick start

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git ffmpeg libsndfile1
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
cp .env.example .env
# Change credentials in .env, and set ENABLE_AUDIO_ANALYSIS=true
python -m pytest -q
python app.py
```

### Enable LV-Chordia on Linux

```bash
python -m pip install -r requirements-lv-chordia.txt
python scripts/run_baseline.py examples/synthetic_chords.wav --output outputs/baseline.json
python scripts/run_lv_chordia.py examples/synthetic_chords.wav --output outputs/lv.json
# Select LV-Chordia in the web dropdown, then upload a short recording.
```

The LV-Chordia package currently installs from its GitHub repository rather than a newly maintained PyPI release. Download/build times vary; ensure you have sufficient free disk space. First attempt a short audio excerpt on CPU before full songs.

### Optional beat research

```bash
python -m pip install -r requirements-beat-this.txt
```

### Compare against held-out annotated reference segments

```bash
python scripts/compare_models.py --reference examples/reference_segments.json --predictions outputs/lv.json outputs/chordmini.json
```

Prediction JSON must have a list of objects `{"start": 0, "end": 2, "chord": "G"}`; alternatively `start_time/end_time` fields work. The example reference is illustrative and MUST NOT be treated as ground truth for arbitrary audio. Build reference files by manual listening and validation.

### Training your worship-specific model

Retain the v0.3 supervised process, using corrected chart JSON and audio in `annotations/`. See below. Do not train on your test songs; evaluate by song rather than by random beat.

## Model selection notes

A richer model may improve chord quality recognition but not necessarily produce reliable bass inversions. Unsupported qualities are emitted as `?`, never silently guessed. Some UI chord spellings remain unsupported in this early version. Keep human review mandatory.

## External tools, models, and licensing

- LV-Chordia: https://github.com/openmirlab/lv-chordia
- ChordMini: https://github.com/ptnghia-j/ChordMini
- Beat This!: https://github.com/CPJKU/beat_this

Source code licenses, weights, and training-audio permissions may differ. Inspect licenses before redistribution/commercialization. Third-party weights are **not included** in this archive.

## Existing v0.3 documentation

# WorshipChart AI v0.3 — One repository, Linux training + Render preview

**MVP status:** Chord chart/Nashville editor and exports are working prototype functionality. Audio inference is a basic chroma/template estimator, **not** an accurate multi-instrument transcription model. Local supervised training uses a simple scikit-learn classifier, not an LLM. Verify each chart with a musician.

## Two environments, one GitHub repository

| Capability | Linux workstation (16 GB RAM) | Render Free preview |
|---|---|---|
| Flask chart editor | Yes | Yes |
| Nashville + transpose + CSV/JSON | Yes | Yes |
| Audio upload and chord approximation | Yes (CPU; 180 s default limit) | No |
| Local dataset preparation | Yes | No |
| Train chord classifier | Yes | No |
| Save chart edits | Local `data/` | Temporary unless `DATABASE_URL` is configured |
| Production web server | Optional Gunicorn | Gunicorn |

Keep the audio dataset and models locally. Commit **code**, test fixtures, and config to GitHub, not private recordings or trained checkpoints. Never upload credentials.

## Install on Ubuntu/Debian Linux

Requirements: 64-bit Linux, Python 3.11 (recommended), 16 GB RAM, FFmpeg, enough disk space (30 GB suggested for experiments). For GPU acceleration, hardware/driver-specific setup is separate.

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git ffmpeg libsndfile1
git clone https://github.com/YOUR-USERNAME/WorshipChartAI.git
cd WorshipChartAI
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
cp .env.example .env
# Edit .env: use your own long, unique password
python scripts/check_setup.py
python -m pytest -q
python app.py
```

Open **http://127.0.0.1:5000**. Log in with the credentials in `.env`. The `.env` file is ignored by Git and loaded automatically for local development; real OS/Render env vars take precedence. The Linux app runs on localhost only by default.

## Try the first audio analysis

- Open the web app and upload `examples/synthetic_chords.wav`.
- Review the estimated tempo and key, and manually correct chords and sections. The beat grid currently starts at time zero: it may not match the musical downbeat. Key estimation and chord confidence are approximate.
- Export **JSON** as a local backup, or save the chart (saved locally in `data/`, which Git ignores).
- Do not assume a displayed chord is correct; review against the recording.

## Collect training data locally

After you have corrected a chart, **export JSON** in the UI or locate its ID in `data/ID.json`. Keep the original permitted audio file. Both files must describe the same recording and use the same BPM/meter/beat grid.

```bash
python scripts/add_training_song.py --song-id original-001 \
  --audio /path/to/your-song.wav --chart /path/to/corrected-chart.json
# Repeat for several distinct songs (minimum three; dozens recommended).
python train.py --manifest annotations/manifest.json
```

This creates `models/chord_model.joblib`. **Only load model files you generated and trust**, because Python pickle/joblib deserialization is unsafe for untrusted artifacts. The Flask audio endpoint detects the model file on the next request and will use it for predictions. You can restart the app to be certain it picks up your new model.

Model labels are initially limited to **12 major + 12 minor** classes; extended/slash chords can be entered in the chart editor but do not train this first model. A model should not be considered production-quality until evaluated against separate songs and compared with the original template baseline. At least three songs are required for the code to run, **not** for statistically reliable generalization.

## Work in VS Code and GitHub Desktop

1. In GitHub Desktop for Linux (community-supported fork, or standard Git CLI), **clone** the GitHub repo onto the Linux computer.
2. In VS Code select **File → Open Folder** and select the cloned repository.
3. Open **Terminal → New Terminal**; activate `.venv`, then run `python app.py` or training commands.
4. Commit and push code changes in GitHub Desktop. Pull remote changes before editing on another computer.
5. `data/`, `annotations/`, `.env`, `models/` and `uploads/` are excluded from Git. Keep a private backup separately.

If the local repo already exists, **do not `git init` again**. Replace source files in the existing clone, review the changes in GitHub Desktop, commit, then push. Use a feature branch (`develop`) for experiments and merge to `main` only after tests pass.

## Deploy preview to Render

`render.yaml` is intentionally CPU-light and Free-tier oriented. It deploys the **same repository** but installs only `requirements.txt` (Flask, Gunicorn, PostgreSQL adapter, dotenv) and sets `ENABLE_AUDIO_ANALYSIS=false`.

1. Push your code to GitHub `main`.
2. Render dashboard → **New → Blueprint** → connect your repository containing `render.yaml` at the root.
3. Provide `APP_USERNAME` and `APP_PASSWORD` when prompted. Use a **new** production password distinct from the Linux one.
4. Wait for the deployment to finish and use its HTTPS URL; `/api/health` is the public health-check path.
5. Preview the chart editor, Nashville numbers, transposition, and exports using **Load example chart**.

### Persistence and limitations

- Without `DATABASE_URL`, Render's filesystem is **ephemeral**: chart edits will disappear after restarts/spin-downs. Download JSON exports for safe backup.
- For durability, attach a managed PostgreSQL database and set `DATABASE_URL` in the Render dashboard. Chart storage will use it automatically. This is **not** configured in the default free Blueprint and may incur cost.
- HTTP Basic Auth is suitable only for a small, private HTTPS prototype. It is **not** multi-user account management; use stronger identity controls before opening the app to a broader audience.
- For later paid CPU transcription, update the Blueprint build command to `pip install -r requirements-audio.txt`, enable `ENABLE_AUDIO_ANALYSIS=true`, and allocate sufficient RAM. Long song analysis should eventually be moved into an authenticated background worker/queue.
- Never train the model inside the Render web process. Train locally and deploy only trusted, tested inference weights as a separate, intentional release process.

## Environment variables

| Variable | Linux default | Render preview |
|---|---|---|
| `APP_USERNAME` | from `.env` | required private env var |
| `APP_PASSWORD` | from `.env` | required private env var |
| `ENABLE_AUDIO_ANALYSIS` | `true` via `.env` | `false` |
| `MAX_UPLOAD_MB` | 20 | 20 |
| `MAX_AUDIO_SECONDS` | 180 | not used |
| `DATABASE_URL` | unset: local JSON | unset: ephemeral JSON |
| `CHORD_MODEL_PATH` | optional trusted joblib file | unused in preview |

## Commands

```bash
python scripts/check_setup.py            # environment check
python -m pytest -q                  # automated tests
python app.py                         # development localhost server
python train.py --manifest annotations/manifest.json
git status                            # see pending source edits
```

Render build: `pip install -r requirements.txt`  
Render start: `gunicorn --workers 1 --threads 2 --timeout 120 --bind 0.0.0.0:$PORT app:app`

## Repository layout

```text
WorshipChartAI/
├── .github/workflows/tests.yml   # CI tests
├── .env.example                  # example; copy locally as .env
├── .gitignore                    # secrets/audio/datasets/model weights excluded
├── app.py                        # Flask API, web auth, chart endpoints
├── storage.py                    # local JSON / PostgreSQL
├── worshipchart/                 # DSP, theory, charts
├── templates/ and static/        # web UI
├── scripts/                      # setup checker + dataset preparation
├── examples/                     # tiny test audio / sample chart
├── tests/                        # automated checks
├── train.py                      # local supervised classifier training
├── requirements.txt              # Render preview base
├── requirements-audio.txt        # optional audio inference dependencies
├── requirements-train.txt        # Linux training dependencies
└── render.yaml                   # Render Blueprint
```

## Permissions

Use audio you own or are permitted to process and store, particularly when creating training datasets or deploying publicly. Chart export is not a substitute for verifying arrangements against the original recordings.
