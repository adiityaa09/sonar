# Sonar

**Lyrics** opens first. Paste a short distinctive line and select Find song.
Automatic lookup uses writing system and common words to select regional
stores. Choose a country to restrict every attempt to one store. Song or
artist retains the India and US title and artist lookup.

**Try spelling variants and shorter phrases** is on by default. Turn it off
to send only the original wording. Apple receives the submitted phrase and
any attempted alternatives. See the [Phase 6 methods and limits](docs/phase6.md).

`POST /identify` accepts JSON such as
`{"words":"how sweet the sound that saved a wretch","region":"auto"}`.
Use 4 or more letters or digits within 300 characters. The optional region
also accepts an uppercase two-letter storefront code. The API combines
store rankings by title and artist and returns up to six candidates.
Set `fuzzy` to false to disable query expansion. The response includes
`searched`, `methods` and `partial` to describe successful lookups and outages.

Apple returns ranked catalog metadata. There is no exact lyric verification
or guarantee of coverage. Common phrases, translations, alternate spellings,
covers and regional availability can all affect the results. No lyrics
are downloaded or displayed. No browser search queries the FMA database.

**My taste** in Discover personalizes rankings with favorite artists, styles
and optional Spotify history JSON. Import and reranking run in your browser.
See [privacy, setup and evaluation](docs/phase7.md).

**Discover** ranks Apple candidates locally with the Phase 2 MiniLM model.
Describe a mood and optionally limit the results to an artist. Compare
catalog order uses the same songs. See [setup and measured limitations](docs/phase5.md).

The API forwards submitted mainstream terms and the storefront to the
[Apple Search API](https://performance-partners.apple.com/search-api).
It keeps song metadata in memory for five minutes and limits uncached
requests to 16 per minute per process. Results link to Apple Music and
a Spotify search. There is no Spotify account connection or audio playback.

## Start an initialized checkout

With Docker Desktop running, open two PowerShell terminals. In the first:

```powershell
Set-Location D:\projects\sonar
docker compose up -d --wait
$env:HF_HOME = 'D:\hf_cache'
$env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = '10'
Set-Location backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app
```

In the second:

```powershell
Set-Location D:\projects\sonar\frontend
npm.cmd ci
npm.cmd run dev
```

Open [Sonar](http://127.0.0.1:5173). Use this exact origin for browser
access. For the online searches, Docker is optional. The local research
API and evaluation workflows below still use FMA and PostgreSQL.

## Architecture

```mermaid
flowchart TD
  CSV[FMA tracks.csv] --> ETL[Pandas cleaning and split]
  ETL --> DB[(PostgreSQL 16 and pgvector)]
  DB --> Docs[Search documents]
  Docs --> MiniLM[MiniLM 384D]
  MiniLM --> DB
  UI[React and TypeScript] --> API[FastAPI search]
  API --> K[Keyword via GIN]
  API --> V[Vector via HNSW]
  DB --> K
  DB --> V
  K --> R[Single ranking or reciprocal rank fusion]
  V --> R
  R --> Output[Ranked tracks]
  R --> Explain[Optional local Qwen]
  Explain --> Check[Citation validation or catalog fallback]
  Check --> Output
  Output --> UI
  DB --> Eval[Offline held-out evaluation]
```

## Phase 1 baselines

200 synthetic queries searched 20,540 held-out tracks. Each source track was
the only known positive. MRR is measured within 100 returned hits.

| Mode | Recall@10 | MRR | nDCG@10 |
| --- | ---: | ---: | ---: |
| Keyword | 0.000000 | 0.000000 | 0.000000 |
| Vector | 0.050000 | 0.034263 | 0.033180 |
| Hybrid | 0.050000 | 0.033107 | 0.033180 |

Vector and hybrid each recovered ten sources in the top ten. Only four
requests produced any keyword matches. The synthetic protocol blocks copied
genre and tag words, which makes exact matching difficult. See the
[full report](docs/results.md) and [methodology](evals/README.md).

## First-time Windows setup

Start Docker Desktop. Install Python 3.12 and Node.js 22.19 or newer. From PowerShell, run the following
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

## Initialize the catalog

Place the [FMA metadata](https://github.com/mdeff/fma#data) tracks.csv file in data/raw.
Run the commands below, then start the frontend in the second terminal as shown above.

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

## Search modes

For a Day 3 catalog, run `python -m app.init_db` from backend once before
starting Uvicorn. The upgrade adds the generated full-text column and GIN index
without rerunning ingestion or embedding. It can lock the table during the upgrade.

| Mode | Example | Score |
| --- | --- | --- |
| keyword | [piano OR guitar](http://127.0.0.1:8000/search?q=piano%20OR%20guitar&mode=keyword) | PostgreSQL ts_rank |
| vector (default) | [quiet piano](http://127.0.0.1:8000/search?q=quiet%20piano&mode=vector) | Cosine similarity |
| hybrid | [piano](http://127.0.0.1:8000/search?q=piano&mode=hybrid) | Reciprocal rank fusion |
| audio (experimental) | [quiet piano](http://127.0.0.1:8000/search?q=quiet%20piano&mode=audio) | Phase 2 cosine plus weighted audio similarity |

Keyword mode runs without MiniLM. Its web syntax applies only to the keyword
branch. Hybrid sends the original text to MiniLM, so keyword exclusions do
not filter semantic results. The top 50 from each list are combined before
applying k. Overlap can leave fewer than k unique hits. Scores are specific
to each mode. See [Day 4 concepts](docs/concepts/day4.md).

Open [a sample search](http://127.0.0.1:8000/search?q=quiet%20piano&k=10&mode=vector)
or run this from a second PowerShell window.

```powershell
$response = Invoke-RestMethod 'http://127.0.0.1:8000/search?q=quiet%20piano&k=10&mode=vector'
$response.results | Select-Object title,artist,genre,score
```

The endpoint accepts 1 to 100 results (default 10) and a nonblank query up to
1,000 characters. The development API searches
only the training partition. See [Day 3 concepts](docs/concepts/day3.md).

For an existing Day 2 database, install the new dependencies and run init_db,
embed and index from the backend directory. Skip the CSV import. Initialization
preserves existing rows. The first embedding run requires internet access to
cache the public MiniLM snapshot. The first vector or hybrid request in a new server process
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

## Evaluation

See [baseline results](docs/results.md), [reproduction instructions](evals/README.md)
and [Day 5 concepts](docs/concepts/day5.md). The synthetic benchmark checks
source-track recovery against 20,540 test tracks. It uses a separate offline
runner so the public API continues to return training tracks only.

## Optional local explanations

Use the [Day 5 CPU runtime and model](evals/README.md#local-generation-prerequisites).
The root .env.example lists LLM_PROVIDER and LLM_MODEL. For an existing checkout
copy those two settings into the ignored root .env. To create a local authentication
key once, run this from the root with the backend venv active. It leaves an existing
key in place. No external provider account is required.

```powershell
python -c "import secrets,dotenv; dotenv.dotenv_values('.env').get('LLM_API_KEY') or dotenv.set_key('.env','LLM_API_KEY',secrets.token_urlsafe(32))"
```

Restart FastAPI after configuration changes. Try [an explained hybrid search](http://127.0.0.1:8000/search?q=piano&mode=hybrid&k=3&explain=true).
Without `explain=true`, retrieval does not start Qwen or add explanation fields.
For each result, `explanation_source` identifies `model` or `fallback`. Check
`cited_genre` and `cited_tags` alongside the plain-text `explanation`.
Treat all returned text as untrusted and render it as text only.

The local server starts on the first uncached request and stops with the API.
A missing local key, unavailable runtime, timeout, invalid JSON or unsupported
citation results in a metadata template. If every result falls back, check
the runtime paths and LLM_API_KEY. Sparse records may have no evidence.
Validation checks the citations. It cannot verify every word of generated prose.

- Up to five explained searches per client IP per rolling minute per worker.
  HTTP 429 includes Retry-After in seconds. Plain searches are unaffected.
- Six concurrent generation slots, 20-second HTTP timeouts and up to two
  retries on transient failures. Start with small k for CPU inference.
- Validated JSON is cached locally under .cache/explanations. Cache entries
  may contain query-related text. Failed generations are never cached.
  No prompts, keys, cache files or model weights belong in Git.

See [Day 6 concepts](docs/concepts/day6.md).

## Checks and limitations

[GitHub Actions](https://github.com/adiityaa09/sonar/actions) runs Ruff,
offline Python tests and the production frontend build on pushes and pull
requests. Run `npm.cmd run build` from frontend to check TypeScript locally.
See [Day 7 concepts](docs/concepts/day7.md).

- The API searches 82,479 training tracks. 20,540 tracks remain reserved for
  evaluation. GIN and HNSW index the full 103,019-track catalog.
- 40,832 tracks lack both genre and tags. 87 have blank licenses. Metadata
  can be incomplete and does not establish reuse rights.
- Approximate retrieval can miss neighbors. The first local model request
  may be slow. Generated prose can contain unsupported claims even when its
  citation fields pass validation.
- The baseline measures synthetic source recovery. Human judgments are pending.
  Keep the local query file for future comparisons.

## Phase 2 retrieval

Fine-tuning the MiniLM query encoder improved top-ten source recovery from
10/200 to 22/200 on the frozen synthetic benchmark. The original encoder
remains the default. See the [comparison](docs/phase2.md), [concepts](docs/concepts/phase2.md)
and [training and opt-in instructions](training/README.md).

## Phase 3 audio reranking

[Audio setup and results](docs/phase3.md) cover the optional reranker.
Top-ten recovery stayed at 22/200. This experiment is available via the local search API.

## Mainstream lookup

Use `GET /mainstream?q=Arijit%20Singh&country=IN` for up to 15 results.
Supported storefronts are IN and US. This endpoint requires internet access.
The response contains title, artist, album, ID and Apple link.

## Phase 4 conversational discovery

Use the legacy `POST /chat` API to refine a mood, ask "Why #2?" or get five more matches.
The local Qwen planner uses the explanation runtime. Hybrid retrieval supplies
the track cards. See [chat setup, API and limitations](docs/phase4.md).
