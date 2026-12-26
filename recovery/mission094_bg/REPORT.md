# Mission094-A — BG: seed312 oscillation root-cause/fix + trim-range widening

2026-12-26, GF180MCU 3.3 V smart-meter AFE, **schematic only, layout
gated, no push, production HOLD/frozen, ≤105 °C, POR42 NOT executed**.
Labels: [M] measured ngspice-42 deck here, [E] arithmetic/model on
[M], [B] behavioral element, [U] unqualified. Inputs: mission093_bg
REPORT (seed312 tran vref 1.1775 V oscillating, trim σ_glob 12.2 mV,
range +38.5/−35.7 mV, ~0.94 % Gaussian saturation tail) + mission092
summary. Deck loads/Bcurv [B]/codes as 093 unless stated.
**Failures retired: 1 schematic-level (const-DAC servo limit cycle —
root-caused, compensated, trap-tran clean nominal/s301/s312 and
gear MC subset nb ≤34.3 mV) + trim-range candidate widened ×2.1
(range +81/−71 mV, Gaussian tail ~0.004 % vs 0.94 %). BG NOT closed /
NOT_QUALIFIED overall** (owed list §4).

Candidate stack: `bg092_cand` (verbatim, md5
1805120bcc52c6aff24a9054a9d6194e) + `bg094_dac_wide`
(standw=10.5u, outw=6u, compensation rzlen=33u/cgplen=160u defaults)
+ `bg090_ptat` (standk=4.8 as simulated in MC; standk=3.7 recentre
recommended, §3).

## Research basis (web check 2026-12-26)

- Gupta & Rincón-Mora ISQED 2005, DOI 10.1109/ISQED.2005.99 (093
  basis): trim range/bits sized from the error distribution; mirror
  mismatch dominates. Here σ is a lower bound (resistor mismatch
  ~unmodelled, package shift unmodelled) [U] — argues for range
  headroom beyond 3σ point estimate, hence ×2 not ×1.5 (§3).
- Two-stage/Miller compensation practice: GBW = gm1/(2πCc), second
  pole must sit ≳2.2× GBW for ~60° PM, series nulling/lead resistor
  moves the compensation zero to LHP and adds phase lead
  (Allen & Holberg rules, via web summaries). Our servo is the same
  two-high-Z-node structure (gp, vr) with a large gate-cap load;
  lead Rz + larger Cc is the textbook fix and is what measured
  (§1). Startup-degenerate-state verification across ramps/corners
  (US 9,342,089, 093 basis) is why trap fine-step tran, not gear
  coarse-step, is the oscillation gate here.

## 1. Seed312 oscillation: reproduce, root cause, fix

### Reproduce + localize [M, scripts/run094_diag312.py, run094_trap_check.py]

093 conditions (ff−40, r50 µs, mismatch seed312, gear 0.5 µs):
vref median 1.1777 V, pp 8.65 mV, period 2.17 µs, nb+ 34.7 mV,
Idd 134.8 µA — reproduced. Internal probes: core nodes quiet
(nt1/nt2/pg/nb pp <0.1 mV) while const-DAC servo nodes swing:
gp pp 240 mV, vr 0.57–3.24 V (relaxation cycle: vr charges to
~3.24 V, gp rises, Pref cuts off, vr discharges through Rref to
~0.57 V), na/gn/gpc/nbc/tail all swinging. Ablations: no const DAC
→ stable 1.2179 V pp 0; no PTAT → still oscillates pp 9.9 mV;
+2 pF on gp → stable 1.2066 V (gear); +2 pF on vr → far worse
(pp 166 mV, period 12.4 µs). **Root cause: const-DAC A1 servo loop
(gp→Pref→vr→A1, plus gp→DAC sink→vref→A1 path) is
undercompensated and limit-cycles; not a BG-core alternate state,
not PTAT, not startup detector** (st final 0.070 V, seed off).
Mean vref sits −29 mV below the compensated value because the
saturated cycle rectifies excess DAC sink current; Idd +13 µA.

Worse than 093 stated: it is design-level, not seed312-only. Trap
fine-step (0.05 µs) ff−40 r50 base DAC: nominal pp 4.08 mV
(vref med 1.1963 V, vr 0.75–2.81 V), s301 pp 0.15 mV (gp pp
36.8 mV), s312 pp 9.18 mV (med 1.1765 V). Gear fine-step nominal
also oscillates pp 4.77 mV — **093's gear 0.5 µs decks numerically
damped the limit cycle in 47/48 decks; s312 was merely the
strongest.** Any future startup-MC oscillation claim needs trap or
fine-step evidence.

### Loop gain [M, scripts/run094_loop_explore{,2}.py, bg094_dac_lb]

Series voltage injection at gp (T=−v(gpa)/v(gpb), TRAN_LOADS, DC
3.3 V, code128/32). Base ff−40 nominal/s312: Tdc 80 dB, first
|T|=1 crossing ~2.1 MHz at phase −169/−171° (PM ~9–11°), worst
phase while |T|>1 is −176/−178°, three crossings with a
gate-cap feedforward plateau |T|≈+6 dB at 5–10 MHz — conditionally
stable at best, consistent with limit cycle. DAC segment gate area
(~1530 µm²) loads gp with ~7 pF [E], so XCgp=2 pF is a minority
capacitor: cgplen 320u (16 pF, +7000 µm²) only reaches PM 16° /
worst −164°. Rejected by measurement: A1 bias reduction
(rbiaslen ≥1440u: OP collapses, vref 0.71–0.97 V — servo starved /
alternate OP), ainw=1.25u (s312 OP collapse), split-gp R alone
(rgpd33: PM 6°; rgpd100: winding −1.0, unstable), Miller cap
gp–vr (worst −178°, winding +0.91), vr cap (tran worse, above;
also broke OP convergence as MIM device).

### Fix candidate [M]

**Lead compensation: Rz = 99 kΩ in series with XCgp enlarged
2 pF → 8 pF** (bg094_dac defaults rzlen=33u, cgplen=160u; Rz is an
ideal R in schematic — ppolyf_u_3k L33u/W1 realization, area
~33 µm², owed [U]; XCgp area 1000→4000 µm² [E, MIM 2 fF/µm²]).
AC ff−40 nominal/s312: worst phase while |T|>1 improves
−176/−178° → −89/−91°, winding −0.06, min|1+T| ≈1.9 (no |T|=1
crossing in 10 Hz–30 MHz; HF feedforward plateau remains at
phase ~0°, Nyquist-clear). Trap tran ff−40 r50: nominal/s301/s312
all pp 0.000 mV, vref 1.2127/1.1958/1.2066 V, settle 68–71 µs,
nb+ 31.1/32.2/33.0 mV, Idd unchanged (122.9/121.1/121.5 µA).
Threshold behaviour noted: rz17 (51 kΩ, 2 pF) fixes nominal/s301
but not s312 (pp 9.7 mV); rz33+4 pF s312 pp 3.9 mV; rz67+8 pF
oscillates both — 99 kΩ/8 pF is the measured sweet spot, not a
monotonic knob. Alternative rz33+4 pF+ainw2.5u also trap-clean
but doubles A1 offset σ (WL 40→10 µm²) for 2000 µm² saving;
rejected on offset/noise.

## 2. Final-candidate verification (compensation + wide DAC, §3)

[M, scripts/run094_final_verify.py] bg094_dac_wide standw10.5u
outw6u + compensation, code128/PTAT32 standk4.8:

- AC loop, worst phase |T|>1: ff−40 −89° (s312 −91°), tt27 −88°
  (s312 −89°), ff105 −90°, ss105 −87°, ss−40 −88° (LOADS deck;
  TRAN_LOADS OP collapsed), Tdc 76–80 dB, winding −0.05…−0.06.
  tt−40 AC OP did not converge to the operating state in either
  load deck [U] — tran evidence below covers cold operation.
- Tran startup MC subset, gear 0.5 µs (093 conditions): ff−40 r50
  seeds301–316: 16/16 started, **nb+ mean 30.6, max 34.3 mV,
  0/16 >50 mV**, vref pp max 0.000 mV, settle ≤73 µs; ss−40 r50
  301–308: 8/8, nb+ max 3.8 mV, pp ≤0.052 mV, settle ≤130 µs
  (detector chatter as 093, st episodes ≤2); ff−40 r1 301–308:
  8/8, nb+ 0.0 mV, settle ≤45 µs. Raw nb ≤50 mV goal holds with
  ≥15.7 mV margin on this subset.
- Trap fine-step ff−40 r50 wide candidate: nominal/s301/s312 pp
  0.000 mV, nb+ 31.2/32.3/33.1 mV, settle 70/69/75 µs. With
  PTAT standk=3.7 spot decks: nominal/s312 pp ~0, nb+ 29.9/32.2 mV.

## 3. Trim-range widening

Requirement [E on 093/094 M]: σ_glob 12.2 mV (093; 094 remeasured
12.7–12.9 mV, CI95 up to ~19.9 mV), 3σ = 36.6 mV, 4σ = 48.8 mV,
plus corner-mean shift, unmodelled resistor mismatch/package
shift. Base range +38.5/−35.7 mV = only ~2.9σ down-side.

Options quantified (nominal tt27 [M], area/power [E]):

| option | range +/− mV | LSB mV | ΔIdd tt27 | Δarea | verdict |
|---|---|---|---|---|---|
| base 8b, atten 8:1 | 38.5/35.7 | 0.291 | — (120.7 µA) | — | tail 0.94 % |
| ×1.5 atten (outw4.5, standw7.5) | 59.5/53.6 | 0.443 | +0.1 µA | ~+17 µm² | tail ~0.03 % [E], CI-high σ thin |
| **×2 atten (outw6, standw10.5)** | **81.0/71.0** | **0.596** | **+0.3 µA** | **~+35 µm²** | **chosen** |
| 9b extra segment | 79.0/69.5 | 0.290 | +6.3 µA | ~+2000 µm², +~7 pF gate cap on gpd | rejected: power/area/loop load; ff105 dn-range compresses to 44.3 mV [M] |
| larger LSB via Rref↓ | ×1.5–2 | 0.44–0.58 | +3.6…+6.4 µA | Rref saves ~2.3k µm² | rejected: servo gm/UGF up, array power |
| const via PTAT codes | ~±5 emergency | 0.58@27 °C | 0 | 0 | rejected: 17 codes/10 mV = 34 µV/K slope, breaks box gate |

Chosen mechanism: attenuation mirror 8:1 → 4:1 (output sink
W3→W6, cascode W3→W6), standing source recentred standw
4.5u→10.5u/finger so centre-code net current ≈ base (−96 nA
design). Array, servo Pref branch and gp gate cap unchanged —
hence §1 compensation carries over (verified §2). Quantization
±0.30 mV vs gate 1.824 mV; DAC INL in mV doubles with LSB
(measured consequence below).

Nominal corners wide2 [M, run094_trim_wide.py + endpoint tran]:
tt27 +81.0/−71.0 LSB 0.596 Idd 121.0 µA; ff−40 +84.1/−73.5;
ff105 +78.6/−69.1 Idd 184.5 µA; ss85/105 dn 69.7/69.3; endpoint
code255 by startup tran where OP decks fell into alternate solver
states (ss−40 dn 72.9, tt−40 73.2, ss27 70.9 mV — OP alternate
state is a deck artifact, tran-reached state is operational;
solver fragility at cold/endpoint codes noted [U]).

Trim MC subset [M]: global+mismatch tt seeds401–416 (paired 093
glob set), untrim27/85, nominal-gain solve, verify −40/27/85/105:
untrim σ 12.88 mV CI95 [9.5,19.9], const-code raw mean 104.0
σ 26.4 codes, **Gaussian saturation tail 0.004 %** (vs 0.94 %
base), 0/16 saturated, codes 75–143. Gate (max|err|≤1.824 mV,
box≤25 ppm/K): 13/16 after one Newton iteration — residual is
doubled INL, not range — **16/16 after production-style const-code
search** (cc−1…−3 at 27/85 °C, run094_trim_refine.py; worst
max|err| 1.75 mV, box ≤10.5 ppm/K). Trim flow must budget the
search (≤6 extra measurements/die [E]).

Integration finding: wide2 centre slope is +38 µV/K (tt centre
offset −6.34/−3.36/−1.46/−0.82 mV at −40/27/85/105) vs base
~+1 µV/K — attenuation-ratio/standing tempco [U mechanism]. PTAT
trim absorbs it (pc mean 45.8, range 39–54 glob tt) but ss-corner
pc mean would reach ~57 [E], rail 63 risk. PTAT standk recentre
measured: standk=2.74 → tt slope ~+9.5 µV/K, pc mean 33.1,
ss pc mean 43.2 (n=5, 3 OP collapses), ff pc 25.3 — but glob gate
14/16 (s405 Newton diverged from collapsed OP; s416 −40 °C err
−3.57 mV by tran, curvature). standk=3.7 spot: s416 passes
(max 0.85 mV), s405 searchable (+2.1 mV pre-search), pc glob mean
~39.5 / ss ~49.6 [E]. **Recommendation: adopt wide2 + standk=3.7,
full trim MC at standk=3.7 owed before freeze**; standk=4.8
numbers above are the fully-simulated fallback.

## 4. Limits / owed [U]

No layout/PEX (XCgp/Rz parasitics, gpd routing, divider), Rz ideal-R
(ppoly realization + TC owed), tt−40 AC OP non-convergence, OP
solver alternate states at cold/endpoint codes (tran-verified
operational, but OP-deck MC at ss/ff corners will hit this),
trim MC ss/ff/global-corner verify + standk=3.7 full MC owed,
resistor mismatch/package shift unmodelled (σ lower bound),
detector hysteresis (ss chatter) still absent, brownout/dwell FSM
and POR42 owner-reserved, chopped/flicker decision elsewhere,
real vref load vs deck 47 pF/100 MΩ, production HOLD. Nothing
pushed.

Files: REPORT.md, MANIFEST.sha256, src/{bg092_cand,bg091_dac,
bg090_ptat_dac,bg093_spc,bg094_dac,bg094_dac_wide,bg094_dac9,
bg094_dac_lb}.spice, scripts/{common094,make094_dac,
run094_diag312,run094_trap_check,run094_loop_ac,run094_loop_explore,
run094_loop_explore2,run094_tran_cand,run094_trim_wide,
run094_trim_wide2,run094_trim_refine,run094_trim_repair,
run094_endpoint_tran,run094_final_verify}.py, decks/, logs/, raw/,
results/*.json. Rerun: cd mission094_bg && python3
scripts/run094_<stage>.py (deck-hash cached; delete logs/*.deckhash
to force — cache key is deck text only, src edits need hash clear).
