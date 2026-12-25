# Command Contract: Feasibility Spike

Run every command from the project root with `.venv` activated.

| Command | Needs first | Does |
|---|---|---|
| `python -m src.spike.check_data` | Internet | Collects 40 packages and saves `src/spike/data/packages.json` |
| `python -m src.spike.check_search` | Saved package data | Runs five searches |
| `python -m src.spike.check_database` | Saved package data, database running | Stores the saved packages and runs one search |
| `python -m src.spike.check_memory` | Nothing | Measures the model's peak memory |
| `python -m src.spike.run_all` | Internet, database running | Runs all four and writes `src/spike/RESULTS.md` |
| `python -m src.spike.cleanup` | Database running | Shows what would be deleted and deletes nothing |
| `python -m src.spike.cleanup --delete` | Database running | Deletes the `spike` schema |

`check_search` and `check_memory` also need internet the first time, to download the model.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Every check that ran passed, or cleanup finished |
| 1 | A check failed, or the command could not finish |

## Output of one check

The last line is always the result, so it is easy to find:

```text
Search quality
  "web framework"
     1. django (pypi)    0.61
     2. ...
     first expected package: rank 1
  queries matched: 5 of 5
PASS  Search quality
```

On failure:

```text
  Problem: The database did not answer at localhost:5432.
  Next step: Start it with the command in specs/001-spike/quickstart.md, then try again.
FAIL  Database
```

Errors never show the database password or a full database address.

## Output of a full run

```text
PASS  Package data
PASS  Search quality
PASS  Database
PASS  Memory
----
PASS  Overall
```

## RESULTS.md

Replaced by each full run. It contains the date, the overall result, a table of the four checks with
key measurements, warnings, and the next step for each failure.
