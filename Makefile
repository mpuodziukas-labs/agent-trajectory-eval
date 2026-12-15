PYTHON ?= python3
export PYTHONPATH = $(CURDIR)/src
export PYTHONDONTWRITEBYTECODE = 1

.PHONY: test mutants regen

# Unit tests, gate (twice, byte-identical), README block check. No network, no model call.
test:
	$(PYTHON) -P -m pytest -q -p no:cacheprovider
	$(PYTHON) -P -m ate.gate --out results.json
	$(PYTHON) -P -m ate.gate --out results.check.json
	cmp results.json results.check.json
	$(PYTHON) -P -m ate.regen --check

# Plants 4 evaluator defects plus a clean control; each defect must trip its breach.
mutants:
	$(PYTHON) -P -m ate.gate --selftest > mutants.out; rc=$$?; cat mutants.out; test $$rc -eq 0 && grep -qx 'selftest 5/5' mutants.out

# Rebuild the README results table from the cassettes (deterministic, seed 20261105).
regen:
	$(PYTHON) -P -m ate.gate --out results.json
	$(PYTHON) -P -m ate.regen

.PHONY: selftest
selftest: mutants  ## planted-bug run: every planted bug must be caught
