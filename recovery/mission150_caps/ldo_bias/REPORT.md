# Mission150 slice B — LDO + BIAS capacitor optimisation
2026-12-30 GF180MCU 5LM, gates ≤105°C, cold −40°C. Candidate
isolated, **NO push, production HOLD, 0 fully qualified**, BG/PGA
untouched. Drawings (no fills): `ldo150_nofill.png`,
`bias150_nofill.png` here and `~/workspace/ldo150_nofill.png`
(53,158 B, verified) / `~/workspace/bias150_nofill.png`
(8,450 B, verified). [M]=measured sim/layout, [E]=estimate/method,
[U]=unproven. Base = LDO140 (123,772 µm²) + BIAS134 (15,001 µm²).

## Verdict — all three shrinks implemented, real bbox saving
| block | change | plate µm² | bbox µm² |
|---|---|---:|---:|
| LDO Cff | 10→**5 pF** | −2,500 | — |
| LDO Cgpre | 5→**2.5 pF** | −1,250 | — |
| LDO repack | east caps 50→38 µm wide, spine 301→285 | 0 | **123,772→117,729 (−6,043, −4.9%)** 327.7×377.7→311.7×377.7 |
| BIAS Cnb | 10→**5 pF** (4→2 units, one row removed) | −2,500 | **15,001→11,014 (−3,987, −26.6%)** 104.9×143.0→104.9×105.0 |
| **Total** | | **−6,250 plate** | **−10,030 bbox** |

Plate saving alone would have given LDO bbox saving **0** (caps
overlay east column/MEGA field, width spine-bound, height
MOS-bound) — the −6,043 is from narrowing east unit caps to
38×26.315 µm (same 2 pF plate area) and moving the shielded spine
16 µm west, proven by fresh PEX below. Freed west slot: Cgpre
plates now 50×20+50×5 over MEGA, ~1,250 µm² plate + drop corridor
usable for decap/fill. Cnb 2.5 pF **rejected** (nb noise density
@819 kHz 75.8 vs 43.4 nV/√Hz at 5 pF, Z@819k 65kΩ).

## Proof before redraw (M140 PEX caps, identical-condition)
Variants base/cff5/cgpre2p5/combo, ngspice42, `sim/sim150.py`
stages ac/loop/step/start/brown/noise/mc/bias/bias_sys + `pm150.py`.
Anchor reproduced exact: base PSRRmin ss−40 **31.07 dB** = M140.
- **PSRR** 9-corner il5m worst: base 31.07 / cff5 31.41 /
  cgpre2p5 31.19 / **combo 31.53 dB** (gate ≥30) [M]. il0.1m worst
  38.19, il10m worst combo 29.86 (base 29.30), vdd3.0 combo 31.61.
  No vm(out) peaking above 0 dB anywhere (max = −PSRRmin).
- **Cout/ESR corners** (100/330 nF × 0.01/1 Ω, il0.1/5m): combo
  ≥ base in 11/12 il5m cells; **retained FAIL**: Cout100n/ESR0.01
  ss−40 il5m combo **28.48 dB** (base 27.85), ss105 29.95 (29.50) —
  pre-existing at this board corner, improved by shrink, not
  caused by it, not relaxed. Spec Cout eff/ESR freeze owed.
- **Stability**: divider-top break loop PM [E method, Cfb/Rz paths
  closed] **88.2–89.8°** all variants/loads/Cout corners, unity
  13–22 kHz, identical (Cff/Cgpre outside divider loop). Closed-
  loop vref→out peaking worst ss105 il0.1m: base 2.02 → combo
  **1.93 dB**; Cout-corner peaking 1.51→1.39 dB. (First fb-series
  injection PM 161° was method-invalid, discarded, decks kept.)
- **Load step** 0.1↔5 mA: combo dip/overshoot/ring equal-or-better
  all corners (ss105 −9.89/+7.12 mV, ring 0.016 mVpp).
- **Startup** r1µs/r10µs, il0.1/5m, 4 corners + prebias 3.6/3.3 V
  (gear/reltol1e-3, M140 precedent; trap decks timed out, solver
  class): combo vs base paired ΔIdd_peak ≤+0.11 mA, Δsettle ≤1 µs,
  no latch, gpre_final≈0, prebias backfeed idd_min ff−40
  −1.03 vs base −1.60 mA. Inrush class unchanged (77.2 mA ff−40
  r1µs; board limit still owed).
- **Brownout** drop0.7V/10µs all corners/loads + drop2.3V/50µs il5m:
  combo backfeed charge/idd_min/recover equal-or-better paired
  (e.g. ss105 d2.3 il5m −19.88 vs −20.40 mA, recover 40.2 vs
  41.0 µs). **Solver timeouts preserved**: d2.3 il0.1m base+combo
  tt27/ss105 and combo ff−40 (600 s, gear and trap) — identical-
  condition solver failure, no verdict; cgpre2p5-only decks
  completed (recover 80.8/107.5 µs, vpeak 2.77/2.78 V, ss105
  vfinal +0.67 mV tail). Deep-dip light-load requal owed.
- **Noise** fnoicor=1: combo = base in-band (49.13 µV tt27 /
  55.06 µV ss105, 0.1–500 Hz), wideband slightly better.
- **MC** mismatch: OP n=24 mean/sigma/latch identical base=combo
  (2.49177 V, σ1.39 mV, 21/24 in-range, 3 solver-latch seeds
  retained); PSRR MC ss−40 n=16 combo worst **31.50** vs base
  31.04 dB.
- **BIAS Cnb** 10/5/2.5 pF: DC identical all PVT k1/k2 (nb
  1.312–1.595 V k1, 1.990–2.237 V k2; Irnb 6.025–6.054 µA k1),
  MC σ identical 7.65 mV, startup settle1% faster at 5 pF
  (6.76 vs 8.59 µs worst), nb noise 0.1–500 Hz identical
  (204.8 µV tt27), 0.1–100k +0.37%, 0.1–1M +3.2%; system LDO
  PSRR/noise with Cnb5 in bias **identical** to Cnb10.
  **Retained risk**: nb noise density @819.2 kHz 22.6→**43.4
  nV/√Hz**, Z@819k 19.7k→37.7kΩ — chop-fold transfer to PGA/ADC
  has no budget/sim [U]; candidate-isolated adoption only.

## Redraw + DRC/LVS [M]
Generators reused: `gen150_ldo.py` (from gen140), `gen150_bias.py`
(from gen134C). East caps Cc 3×38×26.315+38×19.735=7.5 pF,
Cff 2×38×26.315+41.05×12.16=5.0 pF, Cfb east 3×38×26.315 + west
50×20=8 pF, Cgpre 50×20+50×5=2.5 pF; bottom-plate orientation/
shield order unchanged. Attempts preserved: pitch32 MIMTM.1×7,
pitch32.4 MIMTM.1×1 (Cff2/Cfb0 gap), west-Cff2 M3.2a/V3.1 +
LVS mismatch (west channel shift) — all rejected, final east
Cff2 41.05×12.16 same-area.
- LDO150 DRC variant D: **17 violations, all density**
  (DCF.1a×9, DCF.1b, M1–M5.4, MT.3, PL.8) = M140 count,
  **geometry 0**. LVS deep 5LM: `Congratulations! Netlists match.`
  Extracted Cc 7.49968 / Cff 4.998216 / Cfb 7.99982 / Cgpre
  2.5 pF exact.
- BIAS150 DRC: **11 violations, all density, geometry 0**
  (134: 9). LVS match. Extracted Cnb **5.0 pF** exact.

## Fresh PEX sims (Magic lumped-cap [E method], final candidate)
LDO150 PEX: 788 caps 7.93 pF (140: 808/8.24), coupling 7.09 pF,
fb→supply 45.5 fF (140: 48.8), ga→supply 10.0 fF (140: 12.7),
unmapped 0. Combo caps + Cnb5 bias (`sim/pex150_sim.py`):
- **PSRR 9-corner il5m worst ss−40 31.75 dB PASS** (tt27 33.99,
  ss105 32.16, ff−40 40.94); il10m ss−40 **30.13**, il0.1m ≥38.76.
  Cout100n/ESR0.01: ss105 30.17 PASS, ss−40 **28.73 FAIL retained**
  (base140-PEX 27.85 at same corner).
- Step dip ss105 −9.71 mV; startup tt27 r10 55.98 mA/67.8 µs,
  ss105 44.44/73.1, ff−40 63.22/63.0, no latch; noise identical
  in-band; brownout d0.7 recover ≤1 µs, backfeed −0.0026 µC class.
- BIAS150 PEX (511 fF total): nb 1.457652 V, Z@819k 37.0kΩ,
  noise in-band identical, startup settle1% 6.32 µs tt27.

## PPA
LDO 117,729 µm², Iq unchanged 532 µA tt27 class (vout 2.492295 V).
BIAS 11,014 µm², Idd 32.5 µA k1 class unchanged. Combined
138,773→128,743 µm². Envelope refit at assembly owed (LDO −16 µm
width, BIAS −38 µm height); density fill will change M4/M5
coverage (LDO M4 15.7→13.0%, M5 13.5→10.7% pre-fill).

## Retained / limits
Cout100n/ESR0.01 ss−40 PSRR FAIL (above); deep-dip light-load
brownout solver timeouts; Cnb chop-fold noise [U, no budget];
tt27 vdd3.6 AC OP timeout both variants (ss105 v3.6 combo
36.48 dB done); density fill, signoff RC/EM/IR, assembly routing,
inrush board limit, AFE-rail freeze, 3k matching scenario-only —
all as M140/M134. Craft accept pending owner drawing review.
Production HOLD, no push, 0 fully qualified.

## Files / rerun
gen150_ldo.py, gen150_bias.py, ldo150.gds, bias150.gds,
*_augmented.spice, info150_*.json, draw150_*.py, *_nofill.png/.svg,
run_verify150_*.sh, drc/lvs logs+db, extracted150_*.cir,
magic/run_*150.tcl + extraction, pex_map150.py, pex_ldo150.spice,
pex_bias150.spice, pex_stats150.json, sim/sim150.py, sim/pm150.py,
sim/pex150_sim.py, sim/analyze150.py, sim/results150_*.json,
decks/, logs/, raw/. Rerun: klayout030-venv python gen150_ldo.py;
gen150_bias.py; ./run_verify150_ldo.sh; ./run_verify150_bias.sh;
magic extraction; python3 pex_map150.py; python3 sim/sim150.py
<stage>; python3 sim/pm150.py; python3 sim/pex150_sim.py.
