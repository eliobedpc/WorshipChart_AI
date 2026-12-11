# WorshipChart AI — GitHub + Render edition (v0.2)

A private prototype for worship-band **chord charts and Nashville numbers**. The app can display, edit, transpose and export charts. An optional CPU audio analyzer uses chroma templates to propose major/minor chords. This is an **educational transcription baseline**, not an accurate full-score generator.

## What's in this repository

- `app.py` — Flask JSON API, Basic authentication, upload checks, chart exports.
- `storage.py` — local temporary JSON or optional persistent PostgreSQL storage.
- `worshipchart/` — audio DSP, chord and Nashville conversion, chart formatting.
- `templates/`, `static/` — browser editor and test-chart loading.
- `examples/sample_chart.json` — editable demo without heavy dependencies.
- `examples/synthetic_chords.wav` — synthetic audio for testing locally.
- `train.py` — optional offline supervised scikit-learn training for labeled songs.
- `render.yaml` — free Render Blueprint, UI-only by default.
- `requirements.txt` — lightweight web deployment.
- `requirements-audio.txt` — web + full audio analysis dependencies.
- `requirements-dev.txt` — complete local development and test requirements.

## Quick deploy to Render Free (UI + Nashville, audio transcription DISABLED)

1. Create an **empty GitHub repository** for the app.
2. Upload **the contents of this folder at the repository root** (not the enclosing folder). Keep `render.yaml` and `app.py` at the top level.
3. On Render: **New → Blueprint**, connect the GitHub repo and apply `render.yaml`. Alternatively create a Python Web Service manually with:
   - **Build**: `pip install -r requirements.txt`
   - **Start**: `gunicorn --workers 1 --threads 2 --timeout 120 --bind 0.0.0.0:$PORT app:app`
   - **Health check path**: `/api/health`
4. Configure required environment variables **in the Render dashboard**:
   - `APP_USERNAME` — a private username.
   - `APP_PASSWORD` — a **long random unique password**. Do not commit it to GitHub.
   - `ENABLE_AUDIO_ANALYSIS=false` (default).
5. Open the Render URL via **HTTPS**. Your browser will ask for the username/password (HTTP Basic Auth).
6. Select **Load example chart**, edit chords, transpose, and export chord/Nashville/CSV/JSON.

> **Important:** Free web services spin down when idle and have an **ephemeral filesystem**. With no `DATABASE_URL`, saved chart data disappears on restarts/spin-downs. Export JSON to your own computer. Free Render Postgres also has limitations, including 30-day expiration. For ongoing charts, configure a suitable durable PostgreSQL instance/plan. No audio recordings are persisted by this application after processing.

### Configure durable charts (recommended)

Provision a PostgreSQL database that won't expire and set `DATABASE_URL` in Render's Environment tab with its PostgreSQL connection URI. `storage.py` creates the `charts` table when saving the first chart, and uses parameterized queries. With `DATABASE_URL`, chart corrections and chart IDs survive web-server restarts. Chart data is protected by the single application username/password, not by separate user accounts. No object storage is necessary in v0.2 because audio is not retained.

### Enable audio transcription later (paid/increased-memory service)

This feature is **NOT** enabled in the Free Blueprint. It needs more memory and CPU than Render Free provides for reliable use; a paid 2–4 GB RAM compute tier or a separate local worker is a practical starting point. CPU processing can still be slow or time out on long songs.

1. Upgrade the web service to a tier with sufficient RAM (start by testing at least 2 GB).
2. Change Render's **Build Command** to:
   ```bash
   pip install -r requirements-audio.txt
   ```
3. Set `ENABLE_AUDIO_ANALYSIS=true`.
4. Keep `MAX_AUDIO_SECONDS=180` (3-minute limit) initially, and `MAX_UPLOAD_MB=20`.
5. Redeploy and test using short permitted WAV/MP3 files. The `gunicorn --timeout 120` starter setting can terminate long analysis requests; do not treat it as a production job queue. For real recordings or multiple users, run analysis asynchronously in a separate worker, with persistent job storage.

**Caution:** Editing `render.yaml` and redeploying a Blueprint can re-apply Blueprint settings. For a stable paid deployment, update the Blueprint's `plan`, `buildCommand` and `ENABLE_AUDIO_ANALYSIS` rather than relying only on dashboard overrides. Never enable audio analysis on the free 512 MB image; memory exhaustion is likely.

## Local Linux setup

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip ffmpeg libsndfile1
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
export APP_USERNAME=admin
export APP_PASSWORD='replace-this-with-a-strong-private-password'
export ENABLE_AUDIO_ANALYSIS=true
python app.py
```

Go to `http://127.0.0.1:5000` and enter your configured credentials. Run tests with `python -m pytest -q`.

## Git commands (after extracting the archive)

```bash
git init
git add .
git commit -m "Initial WorshipChart AI Render deployment"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPO.git
git push -u origin main
```

Use an existing empty repository. If GitHub reports conflicting remote history, reconcile the histories rather than forcing a push. Ensure `.env`, private audio, dataset files, and trained models are NOT included in commits.

## API endpoints

| Method | Path | Behavior |
|---|---|---|
| GET | `/api/health` | Public health check, no credentials |
| GET | `/api/config` | Authentication required; preview capabilities |
| POST | `/api/demo` | Load demo chart with a new ID |
| POST | `/api/analyze` | Audio inference **only when enabled** |
| POST | `/api/save` | Save corrected chart |
| GET | `/api/chart/<id>` | Retrieve a saved chart |
| POST | `/api/export/chords` | Plain-text chord chart |
| POST | `/api/export/nashville` | Plain-text Nashville number chart |
| POST | `/api/export/csv` | Beat-level CSV |
| POST | `/api/export/json` | Structured chart |

## Security, limitations and next steps

- This is a **private pilot for one trusted operator**. HTTP Basic Auth works behind Render HTTPS; it is not full user authentication or multi-tenant authorization. Use a unique password, rotate it if exposed, and consider session logins and proper accounts for a real church team.
- `/api/health` is intentionally public for Render health checks. Other endpoints require a configured password. Write requests reject cross-origin browser requests.
- Do not publish copyrighted audio, personally identifying metadata, proprietary charts, or private training recordings in a public GitHub repository. Upload only tracks you're permitted to analyze.
- Audio is temporarily processed on-server and then discarded. The application **does not support** an asynchronous transcription queue, audio playback/scrubbing, PDF export, or per-user sharing yet.
- Baseline chord estimates support major/minor triads only and the beat grid is anchored at 0 seconds; outputs require human review. Slash chords and richer Nashville symbols can be manually edited in the chart but are not detected automatically.
- Save corrected charts to train/evaluate future models. Never assume apparent chart agreement establishes ground-truth accuracy.
- Before opening the system publicly, add user accounts, database migrations, object storage, rate limits, job queue, monitoring, input scanning, and scheduled backups.

Official Render references: https://render.com/docs/deploy-flask · https://render.com/docs/free · https://render.com/docs/blueprint-spec
