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
