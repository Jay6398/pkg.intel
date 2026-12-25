# Quickstart: Data Foundation

PowerShell, from the project root.

## 1. Prepare once

```powershell
.venv\Scripts\Activate.ps1
$env:PIP_CACHE_DIR = "D:\pkg-intel\pip-cache"
python -m pip install -r requirements.txt
```

## 2. Start the database and create the test database

```powershell
D:\pkg-intel\pg-env\Library\bin\pg_ctl.exe -D D:\pkg-intel\pg-data -l D:\pkg-intel\pg.log start
D:\pkg-intel\pg-env\Library\bin\createdb.exe -h localhost -U <your-user> package_intel_test
```

Add to `.env`: `TEST_DATABASE_URL`, the same as `DATABASE_URL` but ending in `/package_intel_test`.

## 3. Create the tables and load

```powershell
python -m src.jobs.setup_database
python -m src.jobs.build_package_list
python -m src.jobs.ingest --limit 10
python -m src.jobs.ingest
```

Expected: see [commands.md](./contracts/commands.md). The full load takes under 10 minutes.

## 4. Verify

| Check | Expected |
|---|---|
| `python -m pytest src` | All tests pass |
| Run `setup_database` again | Nothing changes |
| Run `ingest` again | Same counts; most lines say "size unchanged" |
| pgAdmin, `package_intel` > `public` > `package` | 100 full rows (`is_stub` false), plus stubs |
| Compare 5 packages with pypi.org | Version, dependencies and release date match |
| Stop the database, run `ingest` | Plain message, no password |

See [data-model.md](./data-model.md) for the tables.
