# EVO-001 Stage C corrective closure + real analog pilot
Research only, no push, production HOLD. Stage B upstream acquisition
still pending separate authorization. SMIC180 roadmap unchanged.

## Priority 1 verifier defects corrected (src/evidence_adapter.py v2)
- AcceptanceManifest immutable (frozen): mandatory gates, corner
  coverage, expected artifact hashes, topology hash, expected
  provenance. Must be registered via independent control plane
  (register_manifest / load_trusted_manifest pinned digest);
  unregistered/substituted/relaxed manifests rejected.
- Rejected: empty gates/artifacts, duplicate gates/artifacts,
  unbounded gates, topology protection disabled, wrong provenance,
  submitter gates differing from manifest.
- Every submitted measurement validated incl unexpected gates/corners
  (type/unit/finiteness/physical negativity).
- Malformed input -> controlled NOT_QUALIFIED, never exception.
- Artifact hashes computed from submitted bytes; self-declared hash
  strings rejected as proof.
- Evidence digest binds manifest digest, complete measurements,
  computed artifact hashes, provenance, topology, status, gate
  results, errors, verdict.
- Tests: 31/31 pass = original 16 preserved + 15 defect regressions.

## Priority 2 real pilot (pilot/run_pilot.py, pilot_results.json)
GF180 ota_fc_v3 PM closure, ss105, CL=1pF, frozen specs gain>=60dB,
UGB>=10MHz, PM>=45deg. Baseline PM 33.3deg FAIL. Identical budget
12 AC sims/arm; 18 real ngspice sims total incl corner verification.
Scoping disclosure: ~10 exploratory probes preceded counted runs.
- Arm A grid Ccomp 0.25pF steps: 6 sims, 6.0s, winner Ccomp=1.25pF
  PM45.4deg UGB12.04MHz gain72.0dB.
- Arm B sensitivity+secant: 6 sims, 6.3s, winner Ccomp=1.54pF
  PM47.5deg UGB11.09MHz gain72.2dB. Sensitivities measured:
  dPM/dCcomp +15.3deg/pF, input m12->8 +4.3deg, Ibias12->8uA +19deg
  but gain 53.9dB FAIL (falsified lever).
- Honest result: sensitivity did NOT reduce sim count (6 vs 6);
  bought +2.1deg PM margin at -0.95MHz UGB. No CPA improvement claim.
- CPA (aeic.cpa/1.0): sims/wall measured; human+licence unknown =>
  CPA unknown both arms, never 0. Valid designs 1/arm at ss105 specs.
- Independent verifier on B winner (deck+raw bytes, registered
  manifest): QUALIFIED at ss105 gates only.
- Corner verification of winners: PM tt27 41.7/43.7deg, ff105
  40.9/42.9deg FAIL >=45; ss-40 pass. NOT AFE/OTA closure.

## Next binding analog constraint
PM>=45deg across tt/ss/ff corners while UGB>=10MHz and gain>=60dB:
Ccomp alone trades UGB; need second-pole lever (cascode/mirror sizing
or compensation topology) verified all-corner, then settling/noise/MC
and layout/PEX. Historical failures retained; no spec relaxed.
Verdict: CONDITIONAL_PASS research; NOT_QUALIFIED production.
