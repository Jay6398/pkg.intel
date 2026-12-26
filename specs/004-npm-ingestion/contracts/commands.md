# Commands

## `python -m src.jobs.build_package_list [--ecosystem pypi|npm]`

Writes `data/packages.csv` with up to 1,500 names per ecosystem, PyPI rows first. With `--ecosystem`, only that
ecosystem is rebuilt and the other's rows are kept. If a download fails or is too short, the old file stays and
the exit code is 1.

## `python -m src.jobs.ingest [--ecosystem pypi|npm] [--limit N]`

| Option | Meaning |
|---|---|
| `--ecosystem` | Load one ecosystem. Without it, both: PyPI first |
| `--limit` | Packages per ecosystem, from the top of each list. Default 100 |

One run record per command. Each progress line shows the ecosystem:

```text
[101/200] npm  typescript                   loaded (0 dependencies)
```

Ends with `Loaded: N   Failed: N   Stubs in database: N`. Exit code 0 if anything loaded.

## `python -m src.jobs.prepare_search` and `check_search`

No new options. Both now cover both ecosystems.
