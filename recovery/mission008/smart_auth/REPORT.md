# MISSION008 slice D — smart-meter chop bias + auth/git reconcile

**Verdict: CONDITIONAL_PASS. Real (non-stiff) nb bias targeting 1.596 V
cold works: all three sizings PASS chop-cold (−11/−25/−43 µV vs 500 gate),
±25% branch-current sensitivity PASSes. But PVT subset exposes a new
bias-independent FAIL: warm/ff chop error 583–789 µV with natural bias
too — intrinsic term, not nb. Heads exact; mission007's 6-copy auth
residual is CLOSED remotely in both repos. No push; reserved
POR42/C35/PhaseB/screen14/foundry/adoption/freeze not run.**

## 1. Git / auth reconcile (read-only)
- smart-meter-soc `fb3f891ec077283b578057bf7f5e9120553fb458` — exact
  (`git ls-remote` + connector `list_commits`, "Mission007 conditional pass").
- ai-analog-engineer-research `7844b20e242e7585c0d88fac842dbbdc8bf201c4` —
  exact (connector; `gh` CLI unauthenticated, AEIC `ls-remote` fails as private).
- The 6 auth copies absent from mission006 stage are now present remote in
  **both** repos with typed blobs = local live blobs 6/6:
  authorization.py ×2 `0f60e989`, execution_control.py ×2 `820dea41`,
  aeic_loop/agents.py `88635096`, aeic_loop/loop.py `6f8bea8f`
  (paths `recovery/mission/continuous-autonomous*/…`, see results.json).
  AEIC now also has the portable dirs. Mission007 residual defect closed;
  no legacy authorization/loop copy remains at these paths.

## 2. nb bias design (analytic + OP screen)
Natural stack (ss/−40 °C/3.0 V): nb=1.791 V = Vgs_casc-diode 0.823 +
Vgs_ref-diode 0.968 V. Keep topology (L4/L7.9 replicas, low-Z, tracks
cascode), drop Vgs sum 0.195 V to nb≈1.596 V three ways at equal DC to
discriminate output impedance Z (0.5 µA perturbation):

| cand | srcn W | mbncs m | mbnref m | nb cold | Z | diode area |
|---|---:|---:|---:|---:|---:|---:|
| A area | 5 µm | 72 | 12 | 1.598 V | 14.5 kΩ | 3,923 µm² (+3,269) |
| **D balanced** | **2.5 µm** | **36** | **6** | **1.596 V** | **28.4 kΩ** | **1,961 µm² (+1,307)** |
| C current | 0.85 µm | 12 | 2 | 1.596 V | 76.3 kΩ | 654 µm² (+0) |
| natural | 5 µm | 12 | 2 | 1.791 V | 21.9 kΩ | 654 µm² |

D recommended: half branch current, +1.3 kµm², srcn W2.5 (mismatch-safer
than C's 0.85 µm). Analytic sensitivity from mission007 slope
dE/dnb≈−5.38 µV/mV at 1.58–1.61 V; ideal-nb interp at 1.596 V ≈ −50 µV.
OP nb PVT (D): typ27 1.231, typ−40 1.377, ff125 0.801, ss125 1.244,
ff−40 1.159, ss27 1.451 V (natural +0.19–0.29 V higher each).
D srcw sensitivity OP: −25%/+25% → nb 1.570/1.617 V.

## 3. Tran discriminating decks (11 specs, cap 12; BBM20, extractor as mission005/007)
Real bias wired in (stiff Vnb removed, Xbg drives nb_cascn). Pair-avg µV:

| deck | pair µV | nb mean | nb pk-pk | asym mV | gate |
|---|---:|---:|---:|---:|---|
| cold A | −10.6 | 1.597 | 131 mV | −47.2 | PASS |
| cold D | −24.9 | 1.595 | 236 mV | −46.2 | PASS |
| cold C | −43.1 | 1.589 | 468 mV | −46.3 | PASS |
| cold D srcw+25% | −138.0 | 1.616 | 225 mV | −60.8 | PASS |
| cold D srcw−25% | +106.3 | 1.568 | 249 mV | −30.1 | PASS |
| typ27 D / natural | +664.5 / +789.3 | 1.227/1.453 | 284/582 mV | −0.3 | **FAIL both** |
| ff125 D / natural | +724.6 / +680.4 | 0.799/1.070 | 223/496 mV | +0.7 | **FAIL both** |
| ss125 D | +583.4 | 1.241 | 288 mV | −1.0 | **FAIL** |
| ff−40 D | +702.4 | 1.152 | 362 mV | +0.4 | **FAIL** |

Predictions: P1 cold real-bias PASS near ideal **PASS**; P2 A-vs-C <100 µV
**PASS** (32.5 µV spread despite Z 14.5→76 kΩ — non-stiffness second-order
for pair-avg); P3 ±25% sensitivity **PASS** (slope ≈−5.7 µV/mV, matches
analytic); P4 PVT D PASS **FAIL**; P5 natural warm PASS **FAIL**.

Findings:
- Cold fix is real and robust to ±25% current / 5× Z at nominal; margin
  to gate ≥362 µV across sensitivity decks. MC/mismatch still unmeasured.
- **Warm/ff chop error is intrinsic**: asym≈0 yet E≈580–790 µV in every
  warm/ff deck, natural or resized (D improves typ27 by 125 µV, worsens
  ff125 by 44 µV). nb tuning only cancels the cold asym term
  (E≈E0+8 µV/mV·asym); it cannot fix E0. Chop adoption needs E0
  reduction (SC settling/charge-injection/intrinsic offset path), not
  further nb work. Gate assumed 500 µV at all corners — if the spec is
  cold-only, owner to confirm; numbers stand either way.
- nb node swings 131–468 mV pk-pk cold undecoupled (582 mV natural
  typ27), scaling with Z. Pair-avg tolerates it, but settling/SNDR/noise
  impact is unmeasured — decoupling cap (MOS cap, area-costed) or A
  sizing should be evaluated before adoption; not run (cap spent).
- Limits: pb currents ideal 12 µA, chop drive fixed 3.3 V, Vcm fixed,
  nominal only, no MC, 10/11 decks merged from stdout rounding after an
  outer-timeout kill (ff−40 rerun full; labelled in results.json).

Retained FAILs: warm/ff chop intrinsic (new), flicker fnoicor=1 ~78.7 dB
vs 85, 20 mV ceiling 72.77 dB, AFE 0.396 vs 0.33 mm², POR/startup.
Next routine: E0 decomposition warm (ideal-nb sweep typ27 to confirm
nb-independence + BBM/ron sensitivity), Cnb decoupling screen, D-bias MC.
Owner: chop architecture/adoption, all reserved gates.

## 4. Files
`scripts/run_mission008d.py` (OP screen + 11 tran specs, cap 12),
`scripts/finalize.py`, `decks/*.spice` (11, raw deleted/regenerable),
`logs/*.log`, `chop_bias_raw.json`, `results.json`. Replay:
`python3 scripts/run_mission008d.py` (allow >15 min under contention).
