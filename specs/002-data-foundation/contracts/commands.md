# Command Contract: Data Foundation

Run from the project root with `.venv` activated.

| Command | Needs first | Does |
|---|---|---|
| `python -m src.jobs.setup_database` | Database running | Creates or updates the tables |
| `python -m src.jobs.build_package_list` | Internet | Saves the top 1,500 names to `data/packages.csv` |
| `python -m src.jobs.ingest` | Tables, list, internet | Loads the top 100 |
| `python -m src.jobs.ingest --limit 10` | Same | Loads the top 10 |

**Exit codes**: 0 when the command finished, including a load with some failed packages. 1 when it could not
run, when no package loaded, or for a limit below 1.

## Output of a load

```text
[ 1/10] boto3              loaded (4 dependencies)
[ 2/10] packaging          loaded (0 dependencies, size unchanged)
[ 3/10] no-such-name       FAILED: not found
----
Loaded: 9   Failed: 1   Stubs in database: 7
```

## Errors

Plain English with a next step. Never the password or a full database address.

The loader also explains missing tables (run `setup_database`) and a missing list file (run
`build_package_list`).

```text
Problem: The database at localhost:5432 did not answer.
Next step: Start it (specs/002-data-foundation/quickstart.md step 2), then try again.
```
