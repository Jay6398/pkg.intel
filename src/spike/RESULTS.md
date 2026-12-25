# Spike results

Written by `python -m src.spike.run_all`. Each full run replaces this file.

- Date: 2026-12-25 19:32
- Run time: 2.7 minutes

**Overall: PASS**

| Check | Result | Measurements |
|---|---|---|
| Package data | PASS | packages saved: 40; failed requests: 0; downloaded for PyPI sizes: 10.2 MB |
| Search quality | PASS | queries matched: 5 of 5; first expected ranks: 2, 3, 1, 1, 1 |
| Database | PASS | packages stored: 40; search time: 3.9 ms |
| Memory | PASS | peak memory: 512 MB; limit: 1024 MB |

## Warnings

- Package data: keywords missing for 14 package(s)

## Failures and next steps

None.

## What a PASS does not show

- Search: only 40 packages compete. Comparison queries ("alternative to", "equivalent of") can rank the named package or an unrelated one first.
- Database: a few rows with no search index, on this computer. A hosted database and access from GitHub Actions are untested (needed before M7).
- Memory: peak working set on Windows. Committed memory was about twice as high when measured on 2026-12-25, and a host limited to 512 MB may be too small.
