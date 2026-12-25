# Quickstart: Feasibility Spike

All commands are for PowerShell, from the project root.

## 1. Prepare once

```powershell
.venv\Scripts\Activate.ps1
$env:PIP_CACHE_DIR = "D:\pkg-intel\pip-cache"
python -m pip install -r src\spike\requirements.txt
```

Add this line to `.env`, so that the search model is stored on D::

```text
HF_HOME=D:/pkg-intel/hf-cache
```

## 2. Start the database

```powershell
D:\pkg-intel\pg-env\Library\bin\pg_ctl.exe -D D:\pkg-intel\pg-data -l D:\pkg-intel\pg.log start
```

If it says another server might be running, it is probably started already.

## 3. Run the tests

```powershell
python -m pytest src/spike
```

Expected: all tests pass, even without internet or the database.

## 4. Run the checks one at a time

```powershell
python -m src.spike.check_data
python -m src.spike.check_search
python -m src.spike.check_database
python -m src.spike.check_memory
```

Expected: each one ends with a single PASS or FAIL line. See [commands.md](./contracts/commands.md).

## 5. Run everything

```powershell
python -m src.spike.run_all
```

Expected: four results, an overall result, and an updated `src/spike/RESULTS.md`.

## 6. Try the important failure cases

| Try this | Expected |
|---|---|
| Stop the database, then run `check_database` | FAIL with instructions, and no password shown |
| Run `check_database` twice | The same number of packages, no duplicates |
| Rename `src/spike/data/packages.json`, then run `check_search` | A message saying to run `check_data` first |

## 7. Look at the data

In pgAdmin, open `package_intel` > Schemas > `spike` > Tables > `sample_package`.

## 8. Clean up when finished

```powershell
python -m src.spike.cleanup            # preview only
python -m src.spike.cleanup --delete   # deletes the spike schema
```
