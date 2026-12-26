# Quickstart: Plain-English Search

Proves the feature works. Commands are PowerShell, run from the project root. See
[contracts/search.md](./contracts/search.md) for the answers to expect.

## 1. Before you start

The database from `specs/002-data-foundation/quickstart.md` is running and `.env` is filled in.

```powershell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m src.jobs.setup_database   # adds the two new columns
python -m src.jobs.ingest           # collects keywords (needs internet)
```

## 2. Prepare

```powershell
python -m src.jobs.prepare_search   # first run: 100 prepared (downloads the model once)
python -m src.jobs.prepare_search   # second run: 0 prepared
```

## 3. Search

In one terminal:

```powershell
python -m uvicorn src.api.app:app
```

In another:

```powershell
curl.exe "http://127.0.0.1:8000/search?q=HTTP+client+library"
curl.exe "http://127.0.0.1:8000/search?q=alternative+to+requests"
curl.exe "http://127.0.0.1:8000/search?q=requests"
curl.exe "http://127.0.0.1:8000/search?q=video+game+engine"
curl.exe "http://127.0.0.1:8000/search?q="
```

Expect, in order: HTTP libraries best first; no `requests` in the results and `left_out` naming it;
`requests` first; no results and the no-match message; a 422 with a plain reason.

The page at `http://127.0.0.1:8000/docs` lets you try queries in a browser.

## 4. Check the success criteria

```powershell
python -m src.jobs.check_search
python -m pytest src
```
