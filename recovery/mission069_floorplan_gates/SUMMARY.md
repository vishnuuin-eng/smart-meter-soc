# Mission 069 slice C — floorplan DRT bounded + compliance/security gates

2026-12-25. Local only, production **HOLD**, no push/ZIP. Architecture:
owner-chosen parallel AFE + 8 KB imem overlay, 3.3×3.3 mm GF180MCU.

## 1. Bounded DRT attempt — RAN, NOT converged

Mission 068 trial state was **not directly reusable**: its `.odb`/`.def`
were pruned (logs/metrics only, per its SUMMARY). So the identical
1.50 mm²-keepout config was regenerated and continued into DRT:
`trial/pnr/config_trial.yaml` = 068 trial config unchanged except
`DRT_OPT_ITERS: 12 → 3` (bounded); AFE obstruction [380,380]–[2920,971]
(2540×591 µm = 1.50 mm²), 8 imem macros (4 lane-columns × 2 bank rows)
+ 4 dmem = 12 SRAM, trial RTL with imem banks u_b2/u_b3 removed
(PnR-trial only, sim≠PnR — not a production RTL change).
Run: `trial/pnr/runs/RUN_2026-12-25_08-08-32`, logs `trial/pnr/drt069.log`
+ `drt069_resume.log`. Two 45-min hard caps (timeout, exit 124 both):
first synthesis→DRT-start (slowed ~3–4× by parallel-slice CPU
contention, load ~8–10 on 1.5 vCPU; synthesis alone 14 min vs 068's
11.5 min synthesis→GRT), then `--last-run --from
OpenROAD.DetailedRouting` resume for the DRT iterations proper.

Reproduced 068 placement/GRT exactly (deterministic): utilization
45.745%, **GRT total congestion 3** (Metal2: 2 @33.76%, Metal3: 1
@36.97%, M4/M5: 0), wirelength **4,887,229 µm**.

DRT (TritonRoute) violation trajectory, measured:

| iteration | violations at completion | note |
|---|---|---|
| 0 | **10,588** (DRT-0199 final) | 8,351 at 100% was pre-recheck count; regions: 0% until 30% (2,192), 60% 4,393, 80% 6,270. Corrected Mission070 per owner log read |
| 1 | **3,456** (DRT-0199) | −67% vs iter0 final 10,588 |
| 2 | 3,183 at 60% when cap killed it | flattening: −8% at 60% point |
| 3 | not reached | DRT_OPT_ITERS=3 bound not exhausted; time cap hit first |

**Convergence NOT claimed — violations ≠ 0, DRT did not finish.**
Context, honestly: iter0 final magnitude (10,588) is same class as old floorplan
(8,338 @iter0 in 5ab; 259 @iter4 preserved, 231 @iter5 unverified), so
this floorplan's DRT tail looks similar-class, neither proven better
nor worse; the iter1→2 flattening (3,456 → 3,183@60%) is the same
tail-risk shape. No post-route STA/DRC/LVS (DRT incomplete); mid-PnR
STA was clean in 068 and reproduced through step 41 here. PSM power-grid
violations (652,846 in 068, macro-abstract class) unchanged in nature,
not re-counted as a pass.

Resume path preserved: step-40 `.odb` (DRT input) kept in the run dir;
other `.odb`/`.def`/netlists and STA mega-logs pruned (run dir ~430 MB).
Resume: `librelane --pdk-root ~/workspace/pdk --manual-pdk --flow chip
--last-run --from OpenROAD.DetailedRouting --to
OpenROAD.DetailedRouting config_trial.yaml` from `trial/pnr/` — note
resume replays DRT from iteration 0 (~20 min/iteration uncontended on
this VM), so a convergence attempt needs a multi-hour uncontended
window or DRT tuning (density, layer adjustments, pin-access), not
another 45-min cap. Config candidate for production floorplan =
this config, pending RTL freeze (8 KB imem RTL + partition) — trial
RTL must not be promoted as-is.

## 2. Compliance/security gates update — DONE (delta, no invented limits)

`GATES_UPDATE_069.md` + `TRACEABILITY_DELTA_069.csv`, delta on
`../mission068_gates/` (T01–T40, S1–S12, G1–G10 base unchanged).
Licensed IS 16444/13779/15959 texts and tender still absent; **no
numeric limit invented, no compliance claim, no security verdict.**

- Overlay/auth review items **O1–O10**: resident-set freeze (verifier,
  association/authz, crypto, metrology, relay-safety resident),
  verifier chicken-and-egg at 8 KB, verify-then-execute TOCTOU in the
  1 KB dmem window, cross-slot version binding/rollback/torn-update,
  metering continuity under overlay swap/thrash, no secrets in overlay
  images, authz/audit re-measurement, authenticated FW upgrade,
  DFT-window interaction, provisioning rewrite.
- Traceability deltas: T08 power (parallel AFE +2.8–3.6 mW est. vs
  mux), T11 accuracy (simultaneous sampling removes mux phase-comp
  term; adds channel matching/crosstalk/3× trim), T13/T17/T18 upgrade
  scope, T15 tamper, T31–T34 severity up, T38 freeze incl. 8 KB RTL +
  this DRT evidence, T39 parallel-AFE drawn layout; new rows
  **T41–T44** (partition freeze, slot-set rollback, metering-under-
  swap, crosstalk/matching qualification).
- Independent security review: 068 scope/pass-process stands, plus
  O1–O10 individual disposition and overlay-specific evidence pack
  (slot images+hashes, mixed-version/torn-update/thrash negative
  tests, link-map verifier-residency proof).
- Production gates G1–G10 updated in place: G4/G7/G8 widened for
  overlay + parallel AFE; G1/G2/G5/G6/G9/G10 unchanged and still
  blocking (licensed texts, tender, POR42 reserved, flicker,
  type test, owner decisions). Parallel AFE does not retire flicker/
  20 mV/BG-MC/tran-noise FAILs.

## Files
SUMMARY.md (this), GATES_UPDATE_069.md, TRACEABILITY_DELTA_069.csv,
trial/{rtl,pnr} (config candidate, run logs, resumable DRT state).
Production HOLD; nothing pushed/zipped; production RTL/config untouched.
