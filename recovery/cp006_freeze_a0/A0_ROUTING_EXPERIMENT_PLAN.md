# A0 routing experiment plan (CP006) — planned, NOT launched

Gate: signed `OWNER_CONFIRMATION_FORM.md` (CONFIRM) **and**
`recovery/cp005_eda/qualify_env.sh` PASS immediately before launch
(D-05: apt layer non-persistent; routing needs core env, DRC/LVS stages
need Magic/KLayout — KLayout foundry DRC currently BLOCKED, so A0
acceptance cannot include KLayout DRC). Preflight dry-run:
`scripts/a0_preflight_dryrun.py` (PASS CP006, launch blocked on owner).

## 1. Purpose and success definition

First current-netlist routing evidence: DRT violation count + geography
at iter0/iter1 (is the keepout-edge/SRAM-row tail still dominant as on
the stale netlist?), convergence trend iter0→iter1, density achieved.
**Probe success = bounded evidence captured**, not convergence.
Convergence (0 violations) is the campaign acceptance, not A0's.
Never claim continuation of historical 259@iter4 (stale netlist);
never cite 231 (UNVERIFIED).

## 2. Frozen constraints — identical every run

- Candidate `CP005-FREEZE-CANDIDATE-1`, aggregate
  `7ed375ae…b166f`; re-verify with `scripts/verify_freeze.py` at launch;
  any diff aborts before launch (new candidate required).
- Config: byte-copy of frozen `pnr/config.yaml` into the run dir; the
  **only** permitted diff for A0 is the probe cap `DRT_OPT_ITERS 12→2`,
  recorded as a unified diff in `evidence.json`. Frozen originals
  (RTL, config.yaml, both SDC, pdn_cfg.tcl, make_config.py) are never
  edited in place. All other values identical: die/core/keepout,
  density 35%, repair off, fanout 20, CTS NDR root_only, GRT layer
  adj `[0,0.5,0.5,0,0]`, congestion allowed, DRC report/iter, 20 SRAM
  macros fixed, clocks/SDC as frozen, PDK gf180mcuD `354ca965…`.
- Tools identical: LibreLane v3.0.17 / OpenROAD `e1af4a192d` (pnr-venv),
  workspace Magic 8.3.715 (never system 8.3.105); exact argv recorded
  (invocation family of `pnr/run_pnr.sh`:
  `librelane --pdk-root ~/workspace/pdk --manual-pdk --flow chip`).
  No seed is set in the frozen config — record whatever the flow
  reports; do not add one (that would be a second variable).
- Run dir: `recovery/cp006_routing/A0-<UTC>/`, created at launch only.
  Snapshots on: ODB after GRT and after DRT iter1. Snapshot ≠ router
  state (no true DRT checkpoint restore; CP002 split-phase degraded
  trajectory) — snapshots are restart insurance, never continuation.

## 3. Fixed runtime budget (hard caps, owner-adjustable only before launch)

Total **240 min wall-clock hard cap** from launch; no extension without
new owner authorization. Stage caps sum to the total:

| Stage | Cap |
|---|---|
| Preflight + hash verify + env qualify | 15 min |
| Synth / place / CTS / GRT | 105 min |
| DRT iter0 | 60 min |
| DRT iter1 | 45 min |
| Evidence capture + hashing | 15 min |

Historical runs were multi-hour and restart-killed, so these caps are a
bounding device, not a duration promise [estimate]. Exceeding a stage
cap stops the run and classifies it BLOCKED/timeout with evidence
persisted — it is not evidence of non-convergence. Require ≥20 GB free
disk at launch [proposed]; record CPU/RAM/disk in evidence.

## 4. Early-stop criteria (any one stops; evidence persisted first)

1. Freeze-hash or env-qualify failure at preflight → do not launch.
2. GRT congestion ≠ 0 after the allowed-congestion pass.
3. DRT iter1 violations ≥ iter0 (no convergence trend — do not grind).
4. Any stage cap or the 240 min total cap exceeded.
5. VM restart / tool crash → persist logs; do **not** auto-resume as a
   continuation; a relaunch is a new run_id under a new budget decision.
6. Disk free < 5 GB during run [proposed guard].

Normal exit: iter1 completes within budget (violations may be >0), or
violations reach 0 earlier with connectivity clean.

## 5. Reproducible evidence capture

Copy `evidence_template.json` → `<run>/evidence.json`; every field
mandatory (null + reason if unavailable). Minimum: run_id, UTC
start/end, freeze aggregate + manifest file hash, owner-confirmation
ref, config unified diff + copy hash, tool versions, env-qualify
result, exact argv, budget vs wall/stage times, GRT congestion,
placement density achieved, repair-buffer count, post-CTS STA tt
setup/hold, DRT violations per iteration (total + by type/layer/
region — region split must at least separate south-keepout edge,
SRAM rows, east strip, elsewhere), unrouted count, connectivity,
DRC report files + sha256, ODB snapshots + sha256, final netlist/DEF
sha256 if routed, log files + sha256, stop reason, PASS/FAIL/BLOCKED
per acceptance item, next-variable recommendation. Hash every artifact
at capture time; never backfill from historical runs.

Campaign acceptance (ultimately; none met yet): 0 DRT violations,
0 unrouted, connectivity clean, multicorner post-route STA ≥0,
Magic+KLayout DRC clean incl. density/fill, netgen LVS clean, antenna
clean, EM/IR within limits (D-11 resolved or waived with evidence).

## 6. A1–A4 — conditional, one variable each, never stacked

Sequenced **only** as directed by A0 geography; each gets its own
owner-authorized fixed budget (default: same 240 min structure),
identical frozen constraints except its single named variable, same
early-stop and evidence rules. No A1–A4 run is authorized by A0 alone.

| Run | Single variable vs A0 | Launch only if A0 shows |
|---|---|---|
| A1 | SRAM halo 20 µm + SRAM row shift north off keepout edge | violations concentrated at SRAM-row/keepout-edge boundary |
| A2 | Soften south keepout: allow Metal3 crossing, Metal2 blocked | keepout-edge detour congestion dominant, A1 insufficient/not applicable |
| A3 | East-strip density relief / placement density cap via region | east-strip hotspot dominant |
| A4 | Metal4/5 promotion for named tail nets | small residual tail on named nets after A1–A3 direction exhausted |

If A0 iter1→ trend is strong and geography diffuse, the alternative to
A1–A4 is continuing A0-config to full 12 iters as a separately
budgeted run — also owner-authorized, not automatic. If A0 shows no
convergence trend (early-stop 3), do not spend on A1–A4 blindly:
report geography first and let the owner pick the variable.
