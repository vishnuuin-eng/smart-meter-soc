# Mission127 summary
Mosplot 0.7.0 + pygmid 1.2.12 pinned-installed isolated venv, GF180 LUT exported to both,
qualified on CP008 240 + fresh 60 ngspice holdout. Sizing A/B W agreement 0.81% vs ours;
holdout ID/W p95 FAIL both (pygmid 7.4%, Mosplot 35.7% sat) vs ours 2.43% — fenced
cross-check oracles only, CP008 evaluator + ngspice decide. Both silently extrapolate raw;
wrapper fences + abstains, tests PASS. No push, production HOLD.
Repro: create venv, TMPDIR under mission, pip install pinned git URLs in REPORT,
python src/qualify.py, python tests/test_wrapper.py (needs CP008 LUT + ngspice paths).
