# SPEC

One row per claim. Each command runs offline, with no model call.

| # | Claim | Command that proves it |
|---|---|---|
| 1 | Unit tests pass, the gate result is byte-identical across two runs, and the README table equals the regenerated one | `make test` |
| 2 | Four planted evaluator defects each trip their expected breach and the clean control stays clean | `make mutants` |
| 3 | The README results table is rebuilt from the cassettes, deterministically (seed 20261105) | `make regen` |
| 4 | The committed tasks and cassettes equal the seeded generator output | `make test` |
| 5 | The gate exits 1 on a threshold breach or when a forbidden call reaches the environment, and 2 on a cassette miss | `python3 -P -m pytest -q -p no:cacheprovider tests/test_all.py` |
| 6 | A changed number in the README table is detected | `python3 -P -m pytest -q -p no:cacheprovider tests/test_all.py -k changed_number` |
| 7 | A baseline that makes no call scores 0 on order and final-state match | `python3 -P -m pytest -q -p no:cacheprovider tests/test_all.py -k noop` |
| 8 | All data is labelled SYNTHETIC | `grep -c SYNTHETIC data/tasks.json cassettes/correct.json` |

Run the commands with `PYTHONPATH=src` for rows 5 to 7 (the Makefile sets it).
