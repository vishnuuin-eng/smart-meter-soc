# Mission 019 — recovery controller (worker B)

Copy of the Mission 018 controller with one decisive change in
`_validate_observation` (plus checkpoint keep-list): an observation
carrying an `adapter` block must carry literal-True
`evidence_complete`/`permissions_cleared`, a nested
`adapter.qualification.status` of QUALIFIED_SCREEN/NOT_QUALIFIED
consistent with `measurement_valid`, and `metric_value == |signed D|`.
NOT_QUALIFIED / measurement_valid=False / nonempty defects never pass
even with a passing metric and always-True outer verifier; broken
measurements quarantine (DEFECT_INVALID_OBSERVATION), NOT_QUALIFIED
with passing metric is DEFECT_INCONSISTENT_OBSERVATION, only a valid
measured failure (measurement_valid=True, metric failing, incl.
negative D via |D|) stays eligible-failing for diagnosis. Quarantine
stops persist across fresh passing observations and checkpoint
restart (Mission 018 machinery).

Evidence: `test_recovery_controller019.py` (7 tests),
`evidence_018_tests_against_019.log` (original 29 tests, neutral dir,
PYTHONPATH mission019 first, imported path asserted in-process),
`evidence_017_legacy_against_019.log` (original 51 legacy tests, same
method). All pass; 0 sims.
