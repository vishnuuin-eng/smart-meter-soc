# B redesign — gating triple (quasi-static asymptote + dynamic + offset)

**Offline only: 0 ngspice, 0 live runs, 0 MC draws. Verdict:
CONDITIONAL_PASS as a contract proposal; OWNER_APPROVAL_REQUIRED.
No adoption, no architecture change. Limits unchanged 500/500/0.70,
dual reporting retained. F5 preferred research, candB fallback,
production HOLD. Retained FAILs unchanged: REG C05 MC composed FAIL,
tt σ 0.720>0.70 FAIL, fnoicor=1 FAIL, 20 mV FAIL.**
Resume record as instructed: smart c4124a0 / AEIC b7c578f (parent-owned
state files untouched here). Evidence only: `CONTINUOUS_B_A2_OFFLINE3_
REPORT_2026-12-22.md`, `continuous-b-a2-exec/` (controls + raw),
`continuous-mc-contract/MC_CONTRACT_ANALYSIS.md`,
`continuous-offline3-smart/03_ADC_CALIBRATION_FEASIBILITY.md`.
Labels [M] measured existing · [D] derived · [E] estimate · [P]
provisional · [U] unknown. Recompute: `analytic_check.py` →
`results.json`; regression: `test_b_redesign.py` **13/13 PASS** [M, run
this task, pure Python].

## 1. Why B-original failed, in one identity

Per step j (steps dx[3:], 8 alternating steps), signed magnitude error
e_j(t) = (|dx_j(t)| − 0.2 V) in µV decomposes operationally as

```
e_j(t_sample) = q_j  +  s_j·K·Vos  +  d_j        s_0=+1, s_1=−1
  q_j = e_j(t_long) − s_j·K0·Vos    quasi-static asymptote error
  d_j = e_j(t_sample) − e_j(t_long) dynamic settling error
  K0 = 666.7 µV/mV (measured slope 666.6 [M], r=Cs/Cf=0.5)
  Vos = follower offset from the same deck's op print [M precedent]
```

B-original gated only endpoint resid `out(t_sample)−out(t_long)`,
which cancels q_j and Vos identically — hence candB-hot "passed" at
37.3 µV while sitting on a 2,368.9 µV wrong asymptote [M]. It also
gated the wrong dynamic quantity: endpoint resid understates step
dynamic d by 1.8× on candB-hot (37.3 vs 67.2 µV [D]). The legacy
dxmax gate has the opposite defect: it is offset-dominated
(corr 0.9997, k≈666 µV/mV [M]) and arithmetically unreachable for
this offset class — required budget K·(|−0.662|+3·0.954) ≈ 2,349 µV
vs the 500 µV limit [D]. The triple gates each mechanism once, at the
unchanged numeric limits, and dual-reports the composed legacy number.

## 2. The triple — definitions and gates

| gate | quantity (per deck) | limit (unchanged) | scope |
|---|---|---:|---|
| **G1 quasi-static asymptote** | `Q = max_j |q_j|`, q_j as above | **≤500 µV** | det19 each row; MC cold max60 **and** mean+3σ; MC tt reported |
| **G2 dynamic settling** | `D = max_j |d_j|` | **≤500 µV** | same scope as G1 |
| **G3 offset** | Vos distribution: tt sample σ (n=60, CI dual-reported); cold σ + systematic/drift rows (§5) | **σ_tt ≤0.70 mV**; cold §5 | MC tt60+cold60; det Vos reported per corner |

Dual reporting (every table, nothing hidden): legacy dxmax
(max|e_j(t_sample)|), long dxmax, Q, D, pairmean (below), Vos
mean/σ/min/max tt+cold, tail slope. Deterministic legacy dxmax row
retained gated ≤500 as before (no weakening); MC legacy dxmax is
reported, not gated — that is the B amendment the owner is asked to
approve, now with G1 closing the hole B-original opened. G1 is not
redundant vs det legacy: offset can cancel q in legacy
(q=−600 µV, K·Vos=+600 µV reads ~0 on one parity) while G1 still
fails it (regression test `test_offset_cannot_cancel_q`).

**Extraction protocol (pre-registered form).** Long-settle deck as
executed in B controls: phi2 extended 534→2,600 ns, period 3,286 ns,
rst period 200 µs (the retrigger fix [M]), t_sample=phi2+530 ns,
t_long=phi2+2,500 ns, t_mid=phi2+1,500 ns from the same raw (no extra
deck), linear interpolation, endpoints samples 4–11, steps dx[3:],
parity s_0=+1 (dx0 slope +666.6 µV/mV [M]). Cross-checks, fail-closed:
(i) **tail fence** max_j|e_j(t_long)−e_j(t_mid)| ≤50 µV [P] else
asymptote not established → deck invalid, not a pass (controls:
4.9–5.0 µV [D], a ~2.5 µV/500 ns hold-drift class);
(ii) **pairmean** |(mean e_even+mean e_odd)/2| reported as K-free
cross-check only — never gated alone (antisymmetric q=[+600,−600]
has pairmean 0; mutant test); (iii) **K-sensitivity fence**: candidate
K(A)=666.7·A/(A+1.5) µV/mV [E, unvalidated A-dependence] gives q
error ≤3.5 µV at A≥60 dB, 33 µV at 40 dB, 102 µV at 30 dB for
|Vos|≤3.38 mV [D] — if measured corner gain A<40 dB, K0-subtraction
alone is not trusted and the amplitude-scaling q of §6 Phase 1 is
required, else fail-closed. Level-dependent q (q_0≠q_1) is gated, not
averaged away: max over parity is the gate.

## 3. Existing-evidence separation [M/D, recomputed offline]

| control | legacy | long | **G1 Q** | q parity means | pairmean | **G2 D** | endpoint resid | Vos mV | verdict |
|---|---:|---:|---:|---|---:|---:|---:|---:|---|
| F5 cold | 24.1 | 26.9 | **33.6 PASS** | +20.0/−33.6 | −6.8 | **10.8 PASS** | 18.4 | −0.010 | pass |
| candB cold | 276.9 | 279.2 | **36.7 PASS** | +22.3/−36.6 | −7.2 | **12.2 PASS** | 24.5 | −0.452 | pass |
| F5 hot | 696.4 | 677.8 | **675.8 FAIL** | −473.3/−673.8 | −573.6 | **18.7 PASS** | 11.3 | +0.003 | G1 fail |
| candB hot | 2,436.1 | 2,368.9 | **2,092.2 FAIL** | −1,059.4/−2,085.8 | −1,572.6 | **67.2 PASS** | 37.3 | +0.415 | G1 fail |

All µV except Vos. Reading: cold q has a common parity-asymmetry
floor |q_j|≤37 µV across subjects (injection/level class [E]) — 14×
inside G1. Both hot combined-corner (ff+V3.6+T125) controls are
quasi-static failures, not dynamic: D≤67 µV everywhere. F5-hot
failing G1 is not a new failure (legacy 696 already fails there);
the triple correctly attributes it. C05 at the hot corner is [U] —
Phase 2 det19 measures it; no pass is claimed here.

## 4. Reachability proof (analytic, existing classes only)

A gate is *reachable* if an existing evidence class passes it with
margin and *discriminating* if a known/synthetic failure class fails
it; neither is a promise that C05 passes Phase 2.

- **G1 ≤500:** reachable — cold controls Q≤37 µV [D]; C05 MC
  offset-removed residual mean+3σ=36.3 µV, max 24.2 µV, intercepts
  c0/c1 within ±15 µV [M] (sample-time quantities bounding the q
  class). Discriminating — candB-hot Q=2,092 (4.2× over), F5-hot
  676 [D]. Margin for a C05-class candidate ≈14×, so MC mean+3σ
  ≤500 needs σ_Q≲155 µV at mean 37 — plausible, unproven until
  Phase 2 [E].
- **G2 ≤500:** reachable — controls D≤67.2 µV [D], C05 residual class
  ~10 µV RMS [M]. Discriminating — synthetic pure-dynamic d=±800 µV
  fails G2 only (test). Mismatch effect on D distribution is [U];
  that is what Phase 2 MC is for.
- **G3 σ_tt ≤0.70:** reachable class exists — F5 σ_tt=0.565 mV prior
  MC [M]. C05 σ_tt=0.720 **FAIL retained**; the triple does not
  rescue it (margin redesign toward σ≤0.61 remains a separate owner
  item). Independence: each synthetic single-mechanism failure fails
  exactly its own gate (tests), and no term can cancel another's
  gate — the composed-gate defect and the resid-only hole are both
  closed by construction [D].

## 5. Cold offset spec, derived from the ADC calibration budget

From offline3-smart/03 [M/E]: the mandatory metrology HPF already
absorbs systematic −0.662 mV + σ_cold 0.954 mV for the **energy**
row (behavioural precedent σ=2 mV/ch → P sd 0.0003 %); digital cal
absorbs mean+random at cal temperature but single-temp cal leaves
the tt→cold drift **−0.602 mV** (0.30 % of 201 mVpk) fully present;
cal cannot touch in-loop pattern-lock/SNDR, swing/headroom,
creep, Int2/comparator, or flicker rows. Therefore the cold spec
must state which row it gates — proposed form, owner to adopt
before any Phase 2 spend (fail-closed: no pick ⇒ cold row ungated
⇒ triple incomplete ⇒ no adoption):

1. **σ_cold ≤0.93 mV** [P, pre-existing consistency candidate
   0.70×1.325 observed σ ratio; not fitted to data — C05 observed
   0.954 **fails** it, retained]. Setting it ≥0.954 to guarantee
   pass would be weakening-by-construction, not recommended.
2. **Drift row, owner picks purpose:** (a) *energy purpose* — no
   numeric drift gate; HPF mandatory stated in the contract, FW
   option (i) HPF-only, 0 B of the 1,666 B reserve [E]; or
   (b) *DC purpose* — |resid_cal|≤X and |drift tt→cold|≤Y with
   X/Y owner-set; at the illustrative 0.1 %FS scale X=Y=201 µV,
   single-temp cal **fails Y** (602 µV [M]) and only temp-comp cal
   (option v, 250–600 B resident [E] + undesigned temp sensor [U])
   could meet it. Do not set Y≥602 µV to force a pass.
3. **Cal-range row if cal adopted:** coefficient range must cover
   cold µ±3σ = [−3.38, +2.34] mV ⇒ ±3.5 mV range; 8-bit step
   27.3 µV, σ_q 7.9 µV [D] — quantisation not binding. FW options
   [E]: (ii) post-window subtract 180–420 B resident + 6 B coeff,
   (iii) factory zero-input overlay 300–700 B, ~0 resident;
   (ii)+(iii) fits the 1,666 B reserve arithmetically (≥1,246 B
   spare), fit not claimed until a bounded build measurement.
   RTL subtract (iv) is freeze-visible — decide before freeze.
4. **Reported, not gated until owner supplies margin:** |µ_cold|+
   3σ_cold=3.38 mV vs integrator swing margin [U]; systematic det
   Vos per corner; per-die drift σ and VDD-dependence [U].

## 6. Bounded live budget proposal — NOT executed, owner approval required

Exact cap **177 max** (= B151 scope + 26 extraction validation;
unspent expires, contingency infra/extraction-failure only, fresh
pre-registered seed block assigned by parent, dual reporting and
stop rules as §2):

- **Phase 1 — extraction validation, cap 30.** Amplitude-scaling
  long-settle SC: 3 subjects (F5, candB, C05) × 3 corners (tt,
  cold ss+V3.0+T−40, hot ff+V3.6+T125) × 2 step amplitudes
  (0.5×, 1×) = 18 — solves q_j and K·Vos per parity from
  e_j(Δ)=q_j·(Δ/Δ0)+s_j·K·Vos without assuming K0 or q_0=q_1;
  follower+AC-gain decks 3×3=9 (Vos, A for the K fence);
  contingency 3. **Stop rules:** amplitude-solved vs K0-subtracted
  Q discrepancy >50 µV on any subject/corner, or candB-hot not
  G1-FAIL, or either cold control not G1/G2-PASS, or tail fence
  tripped ⇒ extraction invalid, stop, Phase 2 not authorised.
- **Phase 2 — candidate qualification, cap 147** (only on Phase 1
  PASS **and** owner cold-spec pick §5): det19 long-settle SC = 19
  + MC tt60+cold60 long-settle dual extraction = 120 +
  contingency 8. Gates §2 exactly; tt G1/G2 reported (gating tt
  too is an owner strengthening option, default cold-gated to
  match prior contract scope).
- No other spend: no AZ/CDS/chop, no MC203, no trim, no flicker
  closure claim. PPA: zero circuit change [E]; cost is cal
  coefficient/FW per §5 option chosen.

## 7. Failing-first regression spec

`test_b_redesign.py` (13 tests, all PASS against the triple [M])
is written so each test kills a named mutant: B-original
resid-only (passes candB-hot), pairmean-only (antisymmetric q),
endpoint-resid dynamic (1.8× understatement), legacy composed
gate (unreachable, §4), offset-cancels-q, pure-dynamic and
pure-offset routing, identity decomposition, tail fence, and
retained-FAIL non-rescue (tt σ, cold σ candidate, drift vs DC
row). Any future extraction change must keep these green and add
its own failing-first test before spend; a test needing ngspice
fails collection rather than skipping.

## Owner decisions requested

1. Adopt the triple as the B contract amendment (500/500/0.70
   unchanged, dual reporting, det legacy retained) — or refuse,
   leaving MC FAIL as the honest state.
2. Cold-spec purpose pick §5.2 (energy vs DC) + σ_cold 0.93
   adoption; cal FW option (i)/(ii)+(iii)/(v) if any.
3. Phase 1 cap 30 approval (Phase 2 cap 147 only after Phase 1
   PASS + decision 2). Total proposal cap 177, none executed.
4. Unchanged separate gates: tt σ margin, flicker fnoicor=1
   policy, 20 mV, freeze/KLayout, RD-012 HOLD, 3-hourly paused.

Files: `REPORT.md`, `results.json`, `analytic_check.py`,
`test_b_redesign.py`, `MANIFEST.sha256`.
