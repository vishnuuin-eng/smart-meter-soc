# D-27 Ron contract — arithmetic correction note (2026-12-21)
**Flag to owner. Documentation correction only; acceptance freeze,
switch design and live characterisation remain owner-gated. REG
recentring remains BLOCKED at G1 (34/248); no remaining budget spent.
AZ60/blind18 unapproved. F5 preferred research, adoption HOLD.**
## Correction
Contract `continuous-prep/C3_SWITCHES_CONTRACT.md` §3/§4 and
`continuous-layout-ip/REGISTRY_GAPS.md` GAP-SW-01/02 stated
Ron ≤ ~30 Ω from Ron ≤ t_phase/(Cs·ln(1/ε_req)). Arithmetic:
500 ns/(2 pF·ln 4000) = **30,142 Ω ≈30.1 kΩ Int1**; Int2 (0.25 pF)
**241 kΩ**. Ratio vs superseded 30 Ω = **1005×**. Superseded text
preserved in correction banners for audit; no spec relaxed — the
formula and ε_req/t_phase/Cs inputs are unchanged [E].
## Consequences [E model, continuous-d27]
- Ron does not size the switch; injection/feedthrough do (grow with W).
  Practical Wn=1–2 µm: Ron 4.19/2.10 kΩ ss/hot, settling residual
  ≤1.3e-26 @500 ns; dummy-only injection FAIL, bottom-plate required,
  residual BLOCKED on measurement.
- Layout primitive prep (`switch_layout_primitive.py`, tests 3/3):
  gate area Wn2 =2.55 µm² vs superseded 30 Ω sizing 179.6 µm² (70×);
  layout cell factor 3–5 [E/U] ⇒ 7.7–12.8 vs 539–898 µm²/switch;
  ×24 switches [U count] 0.00025 vs 0.0172 mm². Prior D-27 estimate
  0.010–0.030 mm² is therefore LS/driver/routing-dominated, not TG
  gate area. **No AFE fit claim** (keepout gap unchanged).
## Caveats / still BLOCKED
Series-switch count, OTA-loop switch pole (~19 MHz at Wn1 [E]),
DAC/reference path, leakage (400/50 pA budgets), feedthrough budget
TBD, kT/C tight (RSS 7.39 vs ~8 µVrms [E]), LS crowbar/sequencing.
AEIC: GAP-SW equations remain unregistered until measured-vs-model
error under approved budget; corrected budget is the failing-first
prediction to freeze. Owner decision: freeze corrected acceptance
numbers or direct otherwise; separately, REG G1 disposition.
