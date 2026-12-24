# Sonar

Sonar searches music metadata with a local MiniLM encoder and PostgreSQL 16
with pgvector. No audio files or LLM keys are required.

## Windows setup

Start Docker Desktop. From PowerShell with Python 3.12 installed, run the following
for a fresh checkout. Repeat the environment assignments in new shells.

```powershell
Set-Location D:\projects\sonar
$env:HF_HOME = 'D:\hf_cache'
$env:HF_HUB_CACHE = 'D:\hf_cache\hub'
$env:TORCH_HOME = 'D:\torch_cache'
$env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = '10'
$env:PIP_CACHE_DIR = 'D:\pip_cache'
$env:PRE_COMMIT_HOME = 'D:\pre_commit_cache'
New-Item -ItemType Directory -Force -Path $env:HF_HOME,$env:PIP_CACHE_DIR | Out-Null
$env:TEMP = $env:TMP = $env:PIP_CACHE_DIR
py -3.12 -m venv backend\.venv
.\backend\.venv\Scripts\Activate.ps1
python -m pip install --no-cache-dir torch==2.16.0+cpu --index-url https://download.pytorch.org/whl/cpu
python -m pip install --no-cache-dir -r backend/requirements-dev.txt
pre-commit install
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Before first startup, set a private random POSTGRES_PASSWORD in the root .env.
If port 5432 is unavailable, set POSTGRES_PORT=15432. Postgres stores files in the
Docker-managed postgres_data volume inside Docker Desktop's virtual disk.
Changing credentials in .env later will not update existing roles.

If upgrading from the original Windows bind mount, the new volume starts empty.
Existing data/postgres files remain untouched. Back up any custom data before
switching and restore it separately, or reimport the FMA catalog from CSV.

## Run

```powershell
docker compose up -d --wait
Set-Location backend
.\.venv\Scripts\Activate.ps1
python -m app.init_db
# Put the original FMA tracks.csv in data/raw at the repo root before ingestion.
python -m app.ingest
python -m app.ingest.embed
python -m app.search.index
python -m uvicorn app.main:app --reload
```

Open [the health endpoint](http://127.0.0.1:8000/health) for `{"status":"ok"}`.
Stop the API with Ctrl+C. Run `docker compose stop` to stop Postgres.

## Vector search

Open [a sample search](http://127.0.0.1:8000/search?q=quiet%20piano&k=10&mode=vector)
or run this from a second PowerShell window.

```powershell
$response = Invoke-RestMethod 'http://127.0.0.1:8000/search?q=quiet%20piano&k=10&mode=vector'
$response.results | Select-Object title,artist,genre,score
```

The endpoint accepts 1 to 100 results (default 10) and a nonblank query up to
1,000 characters. Scores are cosine similarities. The development API searches
only the training partition. See [Day 3 concepts](docs/concepts/day3.md).

For an existing Day 2 database, install the new dependencies and run init_db,
embed and index from the backend directory. Skip the CSV import. Initialization
preserves existing rows. The first embedding run requires internet access to
cache the public MiniLM snapshot. The first search in a new server process
loads that model into memory. Later requests reuse it.

If interrupted, run `python -m app.ingest.embed` again. Only missing vectors
are computed. Build the index after completion. Keep the pinned model revision
and document format fixed across restarts. Changing either requires re-embedding
the catalog before querying. For ordinary restarts use Compose and Uvicorn alone.

## Verify

From the repo root with the environment active, run `pytest -m "not integration"`
offline or `pytest` with the initialized database. Run `pre-commit run --all-files`
for lint and formatting checks.

See [progress](PROGRESS.md) and [Day 1 concepts](docs/concepts/day1.md).

See [FMA ingestion](docs/data.md) and [Day 2 concepts](docs/concepts/day2.md).
