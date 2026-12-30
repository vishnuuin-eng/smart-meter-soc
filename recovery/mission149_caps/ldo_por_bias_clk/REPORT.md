# Mission149 slice C — capacitor audit LDO140 / POR134 / BIAS134 / CLK134
2026-12-30 GF180MCU 5LM, gates ≤105°C. NO design change, NO push,
production HOLD, 0 fully qualified. [M]=measured sim/layout,
[E]=estimate, [U]=unproven. Table: `caps_audit.csv` (13 rows).

## Headline
- Drawn caps total **21,475 µm² plate** (LDO 15,250 + BIAS 5,000 +
  CLK 1,225 + POR **0**), all one type: MIM `cap_mim_2f0fF`,
  **bottom plate M4 (+CAPMK), top plate M5 (FUSETOP)**, 2.0 fF/µm²,
  VIA4 drops. No MOS cap, no MOM cap anywhere in these blocks [M].
- Plate ≠ bbox cost: LDO caps overlay east-column empties / MEGA
  resistor field, so plate saving only becomes bbox saving if the
  column/field shrinks [E]. BIAS Cnb plates are 33.3% of BIAS bbox
  (5,000/15,001) and carry M4/M5 density — real bbox lever there.
- **Only safe-plausible cut found: LDO Cff 10→5 pF** (−2,500 µm²
  plate) — reducing it *improves* worst-corner PSRR [M]. Cc/Cfb
  cuts fail the 30 dB PSRR gate [M]. Cnb 10→5 pF (−2,500) and
  Cgpre 5→2.5 pF (−1,250) are plausible but system-unproven [U].

## Which metals (owner Q1)
Every drawn cap: M4 bottom plate (w+1.2 × h+1.2, CAPMK marker),
M5 top plate (w×h, FUSETOP), MIM dielectric between, VIA4 array
drops to M3/M1 routing. Bottom plate is always the quiet/driven
net, shielding the top plate from substrate/lower routing; **no
shield above the M5 top plate** — top net sees M5 routing/fill
coupling (density fill not yet drawn, coupling [U]).
Orientation per cap: Cc ga(M4)→gcm(M5); Cff vpre→gpass;
Cfb out→fb (out shields precision fb); Cgpre vsw→gpre;
Cnb vss→nb_cascn; CLK all vss→x/output. LDO fb/ga spine also has
VSS M4 shield trunks (M140) — that is routing shield, not cap shield.
PDK also offers same-density MIM at M2-M3 (3LM) and M3-M4 (4LM),
`cap_mim_2f0_m2m3/m3m4_noshield`, plus 1.5/1.0 fF/µm² variants —
lower-metal MIM saves **zero plate area**, frees M5, but blocks
M2-M4 routing and sits closer to devices/substrate (more parasitic
coupling to the bottom plate, worse for fb/ga/nb_cascn) [E].
Stacking: caps already overlay MOS/resistor fields (that *is* the
stack); a second MIM level does not exist in 5LM PDK options [M].

## MIM vs MOS vs MOM (owner Q2)
PDK audit (`sm141064.ngspice`, `sm141064_mim.ngspice`, KLayout LVS):
- **MIM** 2.0/1.5/1.0 fF/µm², ≤6 V (1.0: ≤20 V), tc1 +14.6 ppm/K
  (2.0), vcr ~9 ppm/V class (linear), leak model r=1/(gleak·A),
  gleak=1.9e-6 S/m² → ~0.5 nA at 3.3 V for 5,000 µm² [M model].
  LVS extraction proven in our flow (all blocks match) [M].
- **MOS cap** exists: `cap_nmos/pmos_03v3` (inversion) and
  `_03v3_b` (in-well), 06v0 variants; PCell `cap_mos.py` exists,
  but MOSCAP LVS derivation/extraction is **commented out** in
  `gf180mcu.lvs` — LVS in our flow unproven [M/U].
  C-V measured M149 (`decks/moscap_cv.spice`, 1,000 µm², tt27):
  cap_nmos_03v3 = 3.98 fF/µm² at V≥1.216 V, 0.67 @0.5 V,
  0.025 @0 V (100× collapse through knee); cap_nmos_03v3_b =
  3.97 @1.216 V, 3.24 @0 V, 0.93 @−3.3 V (gentler, still 4×).
  Corner factor ±10% (ff 0.9 / ss 1.1) vs MIM MC term.
  Model is pure nonlinear C — **no leakage element**; BSIM gate
  current also 0 A in model at all Vg [M] → real gate leakage
  [U], dangerous on fb/nb_cascn/gpre high-Z nodes.
  Density ~2× MIM *gate area only*; with S/D contacts, well,
  guard, spacing, effective ~1.3–1.6× [E]. Tempco/matching:
  no model terms [U].
- **MOM/fringe**: **no PDK device, model, PCell or LVS rule**
  [M]. Custom interdigitated M1–M5 fringe is physically possible
  but density is parasitic-class (~0.1–0.3 fF/µm²/layer-pair [E],
  no PDK data), unextractable as a device in our LVS, value only
  from signoff RC which we don't have. Not a saving; only free
  decap-as-fill where area is already paid. Reject for comp/delay.

Mapping: comp (Cc/Cfb), fb sense, CLK delay/trim → MIM keep
(linearity, swing through MOS knee, matching). Decoupling with
solid DC bias (Cnb nb_cascn≈1.46 V) → MOS `_b` candidate,
saving [E] 5,000→~2,500–3,100 µm² drawn for 10 pF, but leakage/
LVS/noise unproven — **not counted as safe saving**. Startup
Cgpre → MOS rejected (Vcap sweeps through knee during the event
it must control). Cff → MOS rejected (small Vcap near knee).

## Per-block findings
### LDO140 (30.5 pF drawn, 15,250 µm² plate, 12.3% of 123,772 bbox)
M149 bounded sims on M140 PEX decks (anchor reproduced exact:
PSRRmin ss-40 31.07 / tt27 33.41 / ss105 31.60 dB, il5m):
| variant | ss-40 PSRRmin | verdict |
|---|---:|---|
| base Cc7.5/Cfb8/Cff10 | 31.07 | +1.07 dB margin |
| Cff 5 / 2.5 / 0 pF | 31.41 / 31.58 / 31.74 | improves [M] |
| Cc 6 / 4.5 / 3 pF | 30.28 / 28.90 / 26.29 | eats/fails gate |
| Cfb 6 / 4 pF | 30.30 / 28.62 | eats/fails gate |
| Cgpre 2.5 pF | 31.19 | AC-inert |
| combo Cc6+Cfb6+Cff5 | 29.87 (ss105 29.90) | FAIL |
| combo Cc4.5+Cfb4+Cff5 | 26.67 | FAIL |
Load step 0.1↔5 mA: Cff 10→5→0 dip tt27 −7.82→−7.73→−7.65 mV,
ss105 −12.46→−12.32 mV [M, relative; method differs from M140
absolute]. Cff 10 pF is inherited/rounded (5 units), never
optimised down; M108 already showed cff5 helps PSRR +0.9/+1.1 dB.
**Min plausible Cff 5 pF (safe) / 2.5 pF (aggressive)**,
saving 2,500/3,750 µm² plate; risk = light-load peaking,
Cout/ESR corners, startup, MC — none swept at M140 comp [U].
Cc/Cfb were swept *up* (M108 3→6, M140 6→7.5/8) for PSRR;
margin is thin (+1.07 dB, il10m ss105 30.51) — keep.
Cgpre 5 pF inherited since M097, tau=Rgpd·Cgpre=16.5 µs;
2.5 pF plausible: startup ss105 il5m combo Cff5+Cgpre2.5 peak
Idd 44.41 vs base 44.36 mA, settle 73.6 vs 73.8 µs [M];
tt27 startup variants did not finish bounded [U].
Cfo/Cns/Cgc 0.01 pF schematic-only, **not drawn** — delete or
label parasitic budget; Cfo measured inert [M].
External Cout 150 nF / Cpre 100 nF eff (board MLCC, M093 swept,
spec Cout 100–330 nF, Cpre ≥47 nF); Cout variation at M140
compensation retained [U]. No die-area saving there.

### POR134 — zero capacitors [M]
No MIM/MOS/MOM; trip/hysteresis from ratio-8 pair + R_hys.
M132 lumped-parasitic tran +1.7 µs, DC unchanged. Keep zero;
adding MOS/MOM only slows brownout response. Saving 0.

### BIAS134 — Cnb 10 pF, 5,000 µm² plate (33% of bbox)
Inherited from bias049, never swept. M149 AC injection tt27 k1:
|Z|@nb_cascn 100 kHz = 92.6k (10p) / 107.2k (5p) / 112.7k (2p) Ω;
1 MHz = 15.7k / 30.6k / 64.9k; DC 1.4577 V unchanged [M].
No bias-noise→SNDR budget exists, so 5 pF (−2,500 µm²) is
plausible-not-safe; flicker budget is tight (BG ≤38.9 µVrms
class) and nb_cascn feeds every OTA cascode. MOS `_b` swap is
the bigger lever [E −1,900..−2,500 µm² at same 10 pF] gated on
leakage + LVS enable + noise sim. Startup tau 0.9 µs improves
if cut. Density-fill: removing plates breaks M4/M5 density pass.

### CLK134 — 2.45 pF, 1,225 µm² plate (3.4% of bbox)
Cx 10×180 fF delay load (t∝C/Iref, iref DLL knob absorbs
value; M132 unit 7.7 ns vs 8.5 intent at iref12.5), ccomp
4×150 fF skew trim, Cchbrpre 50 fF lag trim. All inherited
from clockgen093, caps never swept (iref swept instead).
Cx 180→90 fF + iref halved saves only 450 µm² plate and
doubles leakage/mismatch fraction [E/U] — not worth it.
MOS rejected (full-swing C-V), MOM unmodeled. Keep MIM.

## Saving summary (plate µm², bbox saving [E] smaller for LDO overlay)
- Safe-plausible: **Cff 10→5 pF = 2,500** (PSRR improves [M],
  needs peaking/Cout/MC confirm before adoption).
- Plausible-unproven: Cnb 10→5 = 2,500; Cgpre 5→2.5 = 1,250;
  Cff 5→2.5 extra 1,250.
- MOS-swap estimate (not safe): Cnb MIM→MOS_b ≈ 1,900–2,500.
- Rejected: Cc/Cfb cuts (PSRR fail [M]), CLK Cx cut (450, risk),
  MOM anywhere (no model/LVS), lower-metal MIM (0 saving).

## Retained / next
Startup tran for Cgpre/Cff variants; light-load peaking +
Cout/ESR sweep at Cff5; bias-noise budget + Cnb system sim;
MOS-cap LVS enable test + leakage data from foundry; fill
coupling to M5 top plates. Files: caps_audit.csv,
ldo_ac_sensitivity.json, ldo_step_sensitivity.json, ldo_startup_sensitivity.json,
cnb_sensitivity.json, moscap_cv.json, decks/, raw/, logs/.
