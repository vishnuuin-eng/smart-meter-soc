# Analog engineering playbook (EVO-001 methodology, reimplemented)
1. Baseline unchanged first; freeze best verified candidate + evidence hashes.
2. Absolute spec gates only — relative win / reward never qualifies.
3. Diagnose first failing branch; narrow edits; bounded screens (8–12, cap 24/mission proposed).
4. Retain falsified hypotheses with preconditions (e.g. switch-width-only, short-L, dummy TG).
5. Independent verifier recomputes flags from raw measurements; submitted flags ignored.
6. Complete corner coverage ≤105°C; missing corner = NOT_QUALIFIED.
7. Topology lock: four-terminal graph + authorized parameter deltas only.
8. Reserve final validation budget; crash-safe single-manifest generation commit.
9. Transfer = code + playbook; re-run training cases after every change (regression).
10. CPA unknown until human/licence/verification costs known; zero valid => CPA undefined.
Smart-meter lessons encoded: Ron(Vcm) asym, bootstrap clock sequencing, BG seed
throttle, seed312 servo limit-cycle compensation, LDO bleeder/2-cap, comparator bucket.

## Pilot lessons (Stage C corrective, measured)
- OTA PM lever ranking ss105: dPM/dCcomp +15.3deg/pF (UGB -9.6MHz/pF);
  input m12->8: PM +4.3deg, UGB -1.4MHz; Ibias 12->8uA: PM +19deg BUT
  gain collapses 68.3->53.9dB (falsified lever, precondition: gain gate).
- Sensitivity arm did NOT use fewer sims than grid here (6 vs 6); it
  bought PM margin (47.5 vs 45.4deg) at UGB cost. Do not claim CPA gain.
- ss105-only PM pass does not close corners: tt27/ff105 PM 41-44deg.
  Binding constraint = PM across corners vs UGB>=10MHz tradeoff.
