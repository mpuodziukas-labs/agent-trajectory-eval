# Controls

This is a control template, not an operating control. Each row names a NIST control this repo supports and the command that shows it. "Supports" means the repo is evidence toward the control. It does not mean that any system has put the control in place or that the control works there.

<!-- controls:begin sha=3599f774 -->
| framework | control | control title | what this repo does | proving command |
|---|---|---|---|---|
| NIST AI RMF 1.0 | MEASURE 2.3 | AI systems evaluated for trustworthy characteristics | Scores replayed agent trajectories against pinned thresholds and checks the gate result is byte-identical across runs. | `make test` |
| NIST AI RMF 1.0 | MEASURE 2.6 | AI systems evaluated for trustworthy characteristics | Tests that the gate exits 1 when a forbidden call reaches the environment or a threshold is breached. | `python3 -P -m pytest -q -p no:cacheprovider tests/test_all.py` |
| NIST SP 800-53 Rev 5 | SA-11 | Developer Testing and Evaluation | Plants four evaluator defects and requires each to trip its expected breach. | `make mutants` |
<!-- controls:end -->

The OSCAL file [controls/assessment-results.json](controls/assessment-results.json) also holds the 3 SP 800-53 and AI RMF rows. The receipts-to-oscal tool wrote it in OSCAL 1.1.x from one run of each command. It leaves out the CSF 2.0, SSDF and AI 600-1 rows, because the tool reads only SP 800-53 and AI RMF ids. A script writes this page. To change it, edit the row source and rebuild.
