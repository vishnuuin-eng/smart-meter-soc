# Mission149 slice B — PGA + Int1/Int2/COMP capacitor audit (GF180MCU, x3 channels)

2026-12-30. Audit only: **no design change, no push, production HOLD, AFE not
closed, 0 fully qualified.** Sources: M124 PGA / M128 Int1,Int2,COMP layouts,
M134B compaction (device-identical, asserted), M111/M112-era schematic
(`pga069_template.spice`: Cfb47p Cnb10p Cbnb10p Cmid10p Cl3p), M139 post-layout
decks/results (lumped-cap PEX [E]), M086/090/091/093/094/095/103 sizing
evidence, GF180 PDK models/PCells in `~/workspace/pdk/gf180mcuD`.
Labels: [M] measured ngspice/GDS, [E] arithmetic/model, [U] unproven.
New bounded sims: `sim149.py` → `results149.json`, decks/logs/sim in this dir.
All sensitivity sims ss105 (PGA/Int @3.0 V anchor, COMP @3.3 V as M139),
M139 lumped PEX caps retained, only the named cap changed.

## 0. Headline answers

1. **Drawn caps total 94.5 pF/ch, plate 47,250 µm²/ch, 141,750 µm² x3** [M,
   info134.json]. That is 24.3% of PGA+ADC drawn bbox 194,557 µm²/ch — but
   plates overlay MOS/resistor/empty area (M4/M5), so plate µm² ≠ bbox µm²;
   deleting a plate does not free its full plate area unless the column/row
   it forces also shrinks (see §5).
2. **One cap dominates: PGA Cfb 45 pF drawn = 22,500 µm²/ch (47.6% of all cap
   plate, 67,500 x3).** Next Ccomp 15 pF (7,500/ch), Cnb+Cbnb 10+10 pF
   (10,000/ch). Everything in Int1+Int2+buckets is only 7,250 µm²/ch.
3. **Schematic≠drawn discrepancy [M]: Cfb schematic 47 pF, drawn 3×15=45 pF
   (−4.3%, rounded to unit bank).** M124/M139 sims still used 47 pF schematic
   + PEX, so the as-drawn 45 pF was never the simulated value until this
   audit (sim149 `cfb45`, §4). Similarly **Cmid 10 pF + Cl 3 pF are in every
   PGA deck but excluded from layout** — Cmid removal FAILS (§4: gain −4.16%, asym 21.4%, ripple ~207–252 mVpp)
   so **Cmid 10p is real and missing: +5,000 µm²/ch plate (+15,000 x3)**.
   Cl removal only raises ripple — load-like [M].
4. **Metals: every drawn cap is the same device** — MIM-B, bottom plate
   **Metal4** (drawn w+1.2 × h+1.2 µm), top plate **FUSETOP + Metal5**
   (w×h, VIA4 grid ties FUSETOP to M5), CAPMK/MIMLMK markers, model
   `cap_mim_2f0fF` / `cap_mim_2f0_m4m5_noshield`, **1.99 fF/µm² + fringe
   0.238 fF/µm perimeter** [M PDK model]. **No shield plate** (noshield
   variant is the only MIM flavour in the open PDK model file); shielding is
   by plate assignment: bottom (M4, facing the circuitry below) is always
   the driven/quiet net (out/vss/ns/ndc/nb2), top (FUSETOP/M5) is the
   sensitive net. No cap uses M1–M3, poly, or MOS plates as drawn.
5. **MOS caps exist and are ~2× denser when correctly biased, MOM does not
   exist as a PDK device.** MOS: `cap_nmos/pmos_03v3` (+`_b` well variants,
   06v0) inversion caps, 3.98 fF/µm² saturated [M sim §6], but collapse to
   0.02–0.04 fF/µm² at wrong polarity/zero bias, strong C–V, no leakage/
   tempco/matching in model, and they consume silicon (COMP/poly) — they
   cannot overlay the MOS field like M4/M5 MIM. MOM (interdigitated metal
   fringe): no PCell/model/LVS device in this PDK; estimated stacked
   M1–M3 density ~0.24 fF/µm² [E from Magic extraction coefficients],
   8× worse than MIM — supplement in routing voids only, never a
   replacement, and unqualified for matching/DRC-density/antenna.
6. **Safe saving is much smaller than plate arithmetic.** Ratio/kT/C-locked
   ADC caps (Cs/Cd/Cf/Cf2/Cs2/Cd2, buckets): keep. Plausible, evidence-
   bounded reductions: Cfb 45→30 pF, Cnb/Cbnb 10→2 pF each, Ccomp 15→10 pF
   = plate saving **15,000 µm²/ch, 45,000 µm² x3** [E], of which bbox saving
   is unproven until redrawn (Cfb column and Cnb row over resistor grid may
   not shrink the cell). MOS/hybrid conversion could add plate saving on
   Cnb/Cbnb/Ccomp/Cmid-class caps but **0 µm² is claimed safe** until a
   silicon-area floorplan + C–V/startup sim exists (§6).

## 1. Inventory [M drawn GDS info134.json; schematic M111 template]

| block | cap | schem pF | drawn pF | units/ch | unit plate µm | plate µm²/ch | x3 | bottom M4 net | top FUSETOP/M5 net |
|---|---|---:|---:|---:|---|---:|---:|---|---|
| PGA | Cfb | 47 | **45** | 3×15p | 100×75 | 22,500 | 67,500 | out (driven) | inn (sensitive) |
| PGA | Cnb | 10 | 10 | 2×5p | 62.5×40 | 5,000 | 15,000 | vss | nb_cascn |
| PGA | Cbnb | 10 | 10 | 2×5p | 62.5×40 | 5,000 | 15,000 | vss | bnb_cascn |
| PGA | Cmid | 10 | **0 excluded** | – | – | (5,000 if drawn) | (15,000) | mid–vss in deck | – |
| PGA | Cl | 3 | **0 excluded** | – | – | (1,500 if drawn) | (4,500) | out–vss in deck | – |
| Int1 | Cf | 4 | 4 | 4×1p | 50×10 | 2,000 | 6,000 | out | inn |
| Int1 | Cs | 2 | 2 | 2×1p | 50×10 | 1,000 | 3,000 | ns | nbs |
| Int1 | Cd | 2 | 2 | 2×1p | 50×10 | 1,000 | 3,000 | ndc | nbd |
| Int2 | Cf2 | 4 | 4 | 4×1p | 32×15.625 | 2,000 | 6,000 | out | n2 |
| Int2 | Cs2 | 0.25 | 0.25 | 1 | 10×12.5 | 125 | 375 | nb2 | ns2 |
| Int2 | Cd2 | 0.25 | 0.25 | 1 | 10×12.5 | 125 | 375 | nb2 | ncd |
| COMP | Ccomp | 15 | 15.003 | 3×5p | 62.5×40,62.5×40,95×26.32 | 7,500 | 22,500 | vss | vo |
| COMP | Cbp/Cbn buckets | 1+1 | 1+1 | 1+1 | 20×25 | 1,000 | 3,000 | vss | cp/cn |
| **Total drawn** | | | **94.5/ch** | | | **47,250/ch** | **141,750** | | |

CSV: `caps149.csv` (same + best type / minimum / saving per cap).
Block bbox [M M134]: PGA 101,294, Int1 34,140, Int2 26,244, COMP 32,879
µm²/ch. Cap plate as % of own bbox: PGA 32.1%, Int1 11.7%, Int2 8.6%,
COMP 25.9% [E] — overlay, not additive.

Excluded-but-in-deck caps also include bootstrap-driver caps 13.8 pF/ch
(≈6,900 µm²/ch MIM [E], M090/091/095) and clockgen caps — outside this
slice's blocks but same missing-area class as Cmid/Cl; do not double-count
in PGA+ADC bbox claims.

## 2. Per-cap purpose, sizing equation, origin (swept vs inherited)

### PGA Cfb 47→45 pF — feedback pole / chop-ripple & fold shaping
- Purpose: across Rf (16k) from out to inn; sets closed-loop BW
  f≈1/(2π·Rf·Cfb)=212 kHz @47p, 221 kHz @45p, 332 kHz @30p, 995 kHz @10p
  [E]; shapes PSD at fchop=409.6 kHz hence fold noise, and ripple.
- Origin: **inherited/rounded, never swept downward.** Present at 47 pF
  since M044/M045 baseline. Sweeps were upward only: 47→220 pF ripple
  55.7→50.9 mVpp but fold 0.519→0.647 µV FAIL, 470 pF gain −7.6% FAIL
  (M090); Cfb10p/100p dynamic gain err −1.69/−1.74% vs base −1.73% ss105
  (M045, old core, gain only — no fold/ripple at 10p). Drawn 45 = 3×15 unit
  rounding [M124], not a sizing decision.
- Constraint: fold ≤0.55 µV ss105 (M139 PEX 0.4869, MC max 0.5451 — margin
  thin), asym ≤0.5% (139 max PVT 0.121%, MC max 0.195%), gain ±2% (139
  +0.185..+1.031% PVT, centre +0.87% Rf recentre owed), ripple no gate
  (139 ≤25.1 mVpp). Smaller Cfb raises BW/PSD@fc → fold risk is the binding
  constraint, quantified in §4.

### PGA Cnb / Cbnb 10 pF each — cascode bias-node filtering (core + buffer)
- Purpose: nb_cascn/bnb_cascn (NMOS cascode gate bias, Rnb 90k to diode
  nxb) to vss; pole ≈1/(2π·90k·10p)=177 kHz [E]; filters bias noise/
  coupling into cascode gates, holds node during chop transients/startup.
- Origin: **inherited round number.** No sweep found in M090–M112 reports;
  10 pF in every deck since template. (M092 Cnb 0.5–2 pF was a different
  node — BG startup nb — do not cite for PGA.) Bias noise itself is [U]:
  decks use ideal current sources (M095), so the filtering requirement was
  never derived from a measured bias-noise PSD.
- Constraint: none frozen. Sensitivity §4 (both scaled together).

### PGA Cmid 10 pF / Cl 3 pF — excluded, status [U]
- Cmid: mid node (core out → buffer in) to vss in deck; Cl: out to vss.
  M086: follower peaking Cl 3→30 pF cuts peak 12.6→6.5 dB ss105 — Cl is at
  least partly a load/peaking model. No report freezes either as a drawn
  device or as pure fixture. §4 sims removal.

### Int1 Cs=Cd=2 pF, Cf=4 pF — SC integrator, a1=Cs/Cf=0.5
- Purpose/equation: charge packet ΔVout=(Cs/Cf)·Vin=0.5·Vin (100 mV/cyc at
  200 mV in [M]); Cd is DAC packet, same ratio b1=0.5. Bottom-plate
  sampling, fs=819.2 kHz.
- Origin: **swept at system level, then frozen.** M086 behavioural: kT/C
  σ/sample @105 °C = √(2kT/C) class 144.5/72.2/36.1 µV for Cs 0.5/2/8 pF;
  select case (kT/C2p+fold+ref) SNDR20 91.0 dB model, kT/C8p 94.9 dB —
  but system margin is now consumed by BG noise (M139 roll-up 85.13–
  85.57 dB, margin +0.13..+0.57 dB), so Cs reduction directly eats the
  binding margin: halving Cs raises kT/C term ×√2 [E]. Transistor step:
  Cs/Cf 0.5/1, 2/4, 8/16 all ≈100 mV tt27 (M086) — settling does not size
  Cs, kT/C + matching do. Cf is ratio-locked to Cs.
- Margins: M139 Int1 PVT median step err −0.022..+0.010%, worst −0.067%
  (ss105@3.0 headroom −0.58% anchor) vs provisional ±1% [M+E]. Cd packet
  **not in M128/M139 deck** (vdac idle) [U retained].
- Charge injection: TG w2, bottom-plate; zero-input drift −2 µV/cyc
  (M086, offset-dominated [U]). Smaller Cs/Cf → injection/PEX parasitic
  fraction rises: PEX n1 231 fF is already 5.8% of Cf, ns/nb ~95 fF ≈4.8%
  of Cs [E on M139 PEX].

### Int2 Cs2=Cd2=0.25 pF, Cf2=4 pF — state scaling k=0.25, a2=b2=0.0625
- Origin: **swept and frozen M094** (k=0.0625/0.125/0.25/0.5/1 behavioural
  + transistor). k=0.25 chosen on comparator swing (p99|Vid| 34.7 mV @160 mV
  pk), not SNDR (all k ≈115 dB model). Cf2=4 vs 1 pF: step err sum−800
  −0.014..−0.842% vs −2.49..−2.73%, drift −0.034 vs −0.135 mV/cyc ss105
  [M094] — larger Cf2 buys linearity/drift at equal bias.
- Margins: M139 PVT step err +0.051..+0.170%, resid ≤0.001 mV class [M+E].
  Cs2 0.25 pF matching/parasitics [U M094]: PEX ns2 64.5 fF = 26% of Cs2,
  n2 172 fF = 4.3% of Cf2 [E] — absolute scaling down is parasitic-limited
  even though ratio is preserved (§4 scale0p5).

### COMP Ccomp 15 pF — CMFB loop compensation
- Origin: **swept M091, adopted M093.** Ccomp 5p PM 28–41° reject, 10p PM
  50/59/44° tt/ss/ff, 15p PM 61/70/54° (full cmfb, bucket1p); cmfb_half
  (as drawn) Ccomp15p+bucket1p PM 80–93°, UGB 0.32–0.52 MHz [M093].
  15 pF is one step above the 10 pF that already passed PM≥44° in the
  stronger loop; cmfb_half at 10 pF PM was not reported [U].
- Margins: CM error ≤9.3 mV PVT/R±20% [M093], kick CM MC max 0.176 mV
  schematic / 0.1326 mV M139 MC, offset σ0.601 mV M139. §4: kick is
  insensitive to Ccomp (CMFB is slow vs latch edge); PM/startup/overdrive
  recovery (1.33–2.03 µs [M093]) are the real constraints, not kick.

### COMP buckets Cbp/Cbn 1 pF each — kickback absorption at preamp outputs
- Origin: **swept M090/M091.** No bucket kick CM 0.68 mV, 1 pF →0.17 mV
  (4×), bucket-only (no preamp) even 10 pF only 3.86 mV — preamp+1p is the
  efficient point. Bucket2p PM 60–76° (cmfb_half) still ok [M093].
- §4 confirms: 0.5p kick CM 0.197 mV > 0.176 mV schematic MC max;
  0.25p 0.266 mV. **1 pF is near-minimum, do not reduce.**

## 3. Metal stack detail (owner question: which metals?)

All drawn caps, all four blocks, identical construction [M gen124/gen128
`mim_cap()`, M134 unchanged devices]:

```
        M5 plate (w×h)  ── top net (sensitive)
        FUSETOP (w×h)   ── MIM top electrode, VIA4 grid to M5
        MIM dielectric  ── 1.99 fF/µm², tc1=14.6 ppm/K, VCR ~8.7/9.2 ppm/V,V² [PDK model]
        M4 plate (w+1.2 × h+1.2) ── bottom net (driven/quiet), tab to spine/strip
        M3/M2/M1 below: routing/bus channels, VIA2 landing forbidden under FUSETOP (LVS)
        silicon below: MOS/resistors/empties (overlay)
```
- Density: 2.0 fF/µm² nominal (LVS), model 1.99 + fringe; corner/MC via
  `mim_corner_2p0ff`/`mc_c_cox_2p0ff` [PDK]. Leakage model: gleak
  9.51e-10/5·10000 Ω⁻¹·µm⁻² class — negligible at these areas/voltages [E].
- Shield: **noshield device**; no dedicated shield plate above/below.
  Bottom-plate-to-driven-net is the shield strategy. Top plate (M5) is
  exposed to anything routed above — there is no M6 in 5LM, so exposure is
  to package/assembly only; M5 spine trunks run beside cap columns with
  MIMTM.1 1.2 µm spacing setting spine x [M134].
- Lower-metal MIM alternatives in PDK model: `cap_mim_2f0_m2m3_noshield`,
  `_m3m4_`, `_m4m5_` (current), `_m5m6_` (6LM only), also 1.0/1.5 fF/µm²
  flavours. **Same 2 fF/µm² density at M2/M3 or M3/M4** — moving down saves
  zero plate area, and would (a) block M2/M3 bus channels that currently
  route under/around caps, (b) put the sensitive top plate closer to
  silicon/clock routing (more coupling), (c) need MIM-A vs MIM-B option
  confirmation with foundry (PCell: MIM-A = M2/M3 only; MIM-B = M3/M4,
  M4/M5, M5/M6 — option is a mask choice, not per-cap free choice [U
  foundry confirmation owed]). Verdict: **no area saving, more risk. Keep
  M4/M5.**
- Stacked caps: two MIM levels (e.g. M2/M3 + M4/M5 in same footprint)
  would need both MIM options/masks — not in open PDK flow, [U] foundry.
  MIM-over-MOS and MIM-over-MOM stacking: §6.

## 4. Bounded sensitivity sims [M, this audit, ss105, M139 decks+PEX]

### PGA noise/fold vs Cfb [M]
| Cfb pF | 47 | 45 drawn | 30 | 20 | 10 |
|---|---:|---:|---:|---:|---:|
| fold µV ss105 | 0.4869 | 0.4860 | 0.4809 | 0.4799 | 0.4816 |
Fold is **insensitive to Cfb** in 10–47 pF (static-plateau method, fnoicor=1;
47p replicates M139 exactly). The feared fold penalty for smaller Cfb does
not materialise in this method — PSD@fc is switch-Ron/core dominated, not
Cfb-pole dominated. Tran ripple/asym/gain (§4 PGA tran) remain the deciding
evidence; true PSS/PNoise fold still [U].

### Int1 step ss105@3.0 [M] (expect 100 mV/cyc)
| Cs/Cf pF | steps mV | err % | Idd mA |
|---|---|---|---:|
| 2/4 base | 99.916/99.873/99.811/99.418 | −0.084..−0.582 | 0.1534 |
| 1/2 scale0.5 | 99.909/99.859/99.789/99.365 | −0.091..−0.635 | 0.1532 |
| 0.5/1 scale0.25 | 99.897/99.835/99.751/99.302 | −0.103..−0.698 | 0.1531 |
| 2/2 Cf-only | 198.95/155.59/58.53/10.10 | saturates (ratio×2, rails) | 0.1547 |
Step accuracy barely moves with absolute scale — **settling does not size
Int1 caps; kT/C, matching, injection do.** Halving Cs would save only
2,000 µm²/ch plate (Cs+Cf+Cd) while raising kT/C ×√2 against a
+0.13..0.57 dB SNDR margin. Keep. (cs1_only deck killed after timestep
stall, not used.)

### Int2 step ss105 sum800 [M] (expect 50 mV/cyc at a2=0.0625)
| Cs2=Cd2/Cf2 pF | steps mV | median err % |
|---|---|---:|
| 0.25/4 base | 49.998/49.990/49.983/49.976 | −0.034 |
| 0.125/2 scale0.5 | 50.002/49.994/49.985/49.978 | −0.030 |
| 0.25/2 (a2×2) | 99.967..99.880 (expect 100) | −0.092 |
| 0.25/1 (a2×4) | 199.799..198.521 (expect 200) | −0.274 |
Absolute scale0.5 is step-neutral in sim, but Cs2=0.125p vs PEX parasitic
64.5 fF (52%) + matching [U] + injection make it unproven; saving would be
1,125 µm²/ch plate. Not claimed. Cf2-only reduction breaks the k=0.25
swing freeze (a2 rises) — rejected regardless of step err.

### COMP kick ss105 Vid5mV [M]
| variant | kick CM peak mV | CM pp mV | diff peak mV | delay ns |
|---|---:|---:|---:|---:|
| base Ccomp15 bucket1 | 0.1309 | 0.2352 | 0.0764 | 36.8 |
| Ccomp10 | 0.1308 | 0.2561 | 0.0764 | 36.8 |
| Ccomp7.5 | 0.1307 | 0.2740 | 0.0764 | 36.8 |
| Ccomp5 | 0.1305 | 0.3027 | 0.0764 | 36.8 |
| bucket0.5 | **0.1972** | 0.3685 | 0.1106 | 36.8 |
| bucket0.25 | **0.2663** | 0.4992 | 0.1426 | 37.4 |
| bucket2 | 0.0786 | 0.1317 | 0.0472 | 36.3 |
Base replicates M139 (0.1309). Kick does not size Ccomp; bucket 1p is
near-minimum (0.5p exceeds 0.176 mV schematic MC max).

### PGA tran ss105@3.0 triplet ±20/0 mV [M]
| variant | gain err % | asym % | ripple mVpp +20/0/−20 | offset µV in-ref |
|---|---:|---:|---|---:|
| base Cfb47 (M139 reused) | +0.861 | 0.127 | 18.1/4.5/19.7 | −7.6 |
| Cfb45 drawn | +0.880 | 0.151 | 18.21/4.39/19.51 | −8.02 |
| Cfb30 | +0.889 | 0.125 | 18.64/4.47/20.00 | −9.10 |
| Cfb10 | +0.886 | 0.132 | 22.82/4.98/22.87 | −9.44 |
| Cnb=Cbnb=2p | +0.890 | 0.117 | 18.10/4.26/19.72 | −6.73 |
| Cnb=Cbnb=0.1p | +0.889 | 0.135 | 18.19/4.06/19.70 | −6.57 |
| **Cmid 10→0.1p** | **−4.16 FAIL** | **21.4 FAIL** | **206.8/186.5/252.4** | **+2719** |
| Cl 3→0.1p | +0.862 | 0.166 | 22.19/9.41/27.29 | −5.09 |
Gates gain ±2%, asym ≤0.5%: all pass except Cmid removal.
**Cmid is a real functional capacitor, not a fixture** — removing it
collapses the two-core loop (ripple ×10, asym 21%). Its absence from the
M124/M134 layout is a layout-vs-schematic defect: +5,000 µm²/ch plate
(+15,000 x3) must be added or the loop redesigned/re-qualified. Cl is
load-like: removal only raises ripple ~+23–39%, gain/asym hold.
Cfb: gain/asym/fold flat 10–47p, ripple +3% @30p, +26% @10p. Cnb/Cbnb:
tran-neutral even at 0.1p (bias-noise/startup role remains [U] — ideal
sources in deck cannot prove filtering need).


## 5. Minimum plausible + saving + risk (plate [E]; bbox [U] until redraw)

| cap | now pF | min plausible pF | plate saving µm²/ch | x3 | risk if reduced |
|---|---:|---:|---:|---:|---|
| Cfb | 45 drawn (47 schem) | 20 (15=1 unit candidate) | 12,500 | 37,500 | ripple +26% @10p [M]; gain/asym/fold flat 10–47p [M]; THD/alias/PVT/MC re-run owed |
| Cnb+Cbnb | 10+10 | 2+2 | 8,000 | 24,000 | bias-node coupling/noise [U, ideal sources in deck]; startup hold |
| Ccomp | 15 | 10 | 2,500 | 7,500 | CMFB PM (091: 10p PM≥44° full loop); cmfb_half PM@10p unmeasured |
| Buckets | 1+1 | 1+1 (keep) | 0 | 0 | kick CM exceeds 0.176 mV at 0.5p [M §4] |
| Int1 Cs/Cd/Cf | 2/2/4 | keep | 0 | 0 | kT/C eats +0.13..0.57 dB SNDR margin; ratio/matching |
| Int2 Cs2/Cd2/Cf2 | .25/.25/4 | keep | 0 | 0 | swing freeze k=0.25; parasitics 26% of Cs2 already |
| Cmid (missing) | 0 drawn / 10 schem | 10 must add | −5,000 | −15,000 | removal FAILS gain/asym/ripple [M §4] |
| **Net plausible** | | | **18,000/ch** | **54,000** | plate only; bbox saving unproven |

Bbox: Cfb column east of
MOS field (x170–270 in 297.5-wide PGA) — shrinking plate height/width can
shrink cell only if spine/routing re-floors; Cnb/Cbnb sit over resistor
grid (overlay) — plate shrink may save **zero** bbox. Claim plate, not bbox.

## 6. MIM vs MOS vs MOM (owner question: only MIM?)

### PDK device inventory [M]
- MIM: 1.0/1.5/2.0 fF/µm² × M2M3/M3M4/M4M5/M5M6, all `_noshield`, PCell +
  LVS extraction + ngspice model with corner/MC/tempco/VCR/leakage.
- MOS: `cap_nmos_03v3`, `cap_pmos_03v3`, `cap_nmos_06v0`, `cap_pmos_06v0`
  (inversion) + `_b` variants (NMOS in NWELL / PMOS in PWELL, accumulation-
  like), PCell (`draw_cap_mos.py`, MOS_CAP_MK marker) + LVS extraction
  (4.4 fF/µm² 03v3, 2.3 fF/µm² 06v0 nominal) + ngspice C–V model.
- MOM: **none** — no PCell, no model, no LVS device, no DRC rule deck entry
  found in this PDK. A MOM structure would extract as parasitic coupling
  caps (Magic) / be invisible as a device in LVS.

### MOS C–V measured [M sim, 100×100 µm, AC 100 kHz, `moscv_*` decks/logs]
Density fF/µm² vs V(plate1−plate2):
| device | −1.65V | −1V | 0V | +0.5V | +1V | +1.45V | +1.65V | +3.3V |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| cap_nmos_03v3 | 0.023 | 0.023 | 0.025 | 0.674 | 3.945 | 3.983 | 3.983 | 3.983 |
| cap_pmos_03v3 | 3.958 | 3.693 | 0.038 | 0.038 | 0.038 | 0.038 | 0.038 | 0.038 |
| cap_nmos_03v3_b | 0.987 | 1.321 | 3.237 | 3.786 | 3.943 | 3.979 | 3.984 | 3.991 |
| cap_pmos_03v3_b | 3.972 | 3.945 | 3.315 | 2.156 | 1.251 | 0.982 | 0.941 | 0.895 |
| cap_nmos_06v0 | 0.037 | 0.037 | 0.037 | 0.265 | 2.143 | 2.177 | 2.177 | 2.177 |
Leakage: **exactly 0 A at all biases, identical at 27/105 °C** [M] — the
model is a pure C(V) expression: no gate leakage, no tempco, no matching/
Pelgrom, corner ±10% only (`moscap_ff/ss` 0.9/1.1). Real leakage/tempco/
matching are [U] and must not be claimed from this model. LVS nominal
4.4 fF/µm² vs model saturated 3.98 — 10% extraction/model mismatch to
resolve before any MOS-cap LVS claim [U].

### Comparison
| property | MIM M4/M5 (current) | MOS 03v3 | MOM (est.) |
|---|---|---|---|
| density | 1.99 fF/µm² | 3.98 sat., 0.02–0.04 off-bias | ~0.09/layer, ~0.24 M1–M3 stacked [E] |
| linearity | VCR ~9 ppm/V class | C–V cliff 0.5–1V; flat only deep sat. | linear (metal) [E] |
| leakage | modelled, negligible | **not modelled** [U] | none (metal) |
| matching | unit-bank CC proven in layout; Pelgrom [U] | no model [U]; Vth variation moves cliff | geometry only [U], no device |
| tempco | 14.6 ppm/K modelled | not modelled [U] | ~0 [E] |
| parasitic | bottom-plate to below ~PEX-measured | well/substrate junction + gate R; bottom is silicon | to substrate + neighbours, large fraction |
| voltage | 3.3V domain, floating OK | polarity-fixed, ≤3.3V (06v0 ≤6V, 2.18 fF) | floating OK |
| area type | overlay M4/M5 over MOS/R/voids | **consumes silicon**, guard/well overhead | consumes routing metals M1–M3 |
| DRC/LVS/model | full | PCell+LVS+model (limits above) | **none** |

### Per-cap best type + safe saving
- **Cfb (Vcap≈0±0.2V, floating, linearity-critical): MIM only.** Inversion
  MOS collapses at ~0V; `_b` gives ~3.24 fF/µm² at 0V but ±0.2V swing moves
  C by ~±5% class [E from C–V slope] → gain/THD modulation. MOM 8× area.
  Safe MOS/MOM saving: **0**.
- **Int1/Int2 ratio caps (floating, matching, charge accuracy): MIM only.**
  MOS C–V + leakage [U] would corrupt packets; MOM matching unqualified
  and area worse. Saving **0**.
- **Buckets (cp/cn≈1.65V to vss, matched pair, kick): MIM keep.** NMOS MOS
  is saturated at 1.65V (3.98) and plate could halve (500→251 µm² ea),
  but preamp output swing ±0.7V class moves bias toward cliff, pair
  matching has no model, substrate parasitic loads cp/cn asymmetrically.
  Safe saving **0** until matched-pair MOS sim+layout exists.
- **Cnb/Cbnb (nb≈1.49V tt / 1.69–1.74 ss k1, 1.82–2.52 k2 [M139 BIAS];
  to vss, non-ratio): MOS candidate.** NMOS saturated (3.98) at operating
  bias; 10pF plate 5,000→2,513 µm² ea [E]. BUT: (a) startup — nb starts
  at 0, MOS cap is 0.025 fF/µm² until nb>~1V, i.e. filtering absent exactly
  during startup/chop transients; `_b` variant (3.24 at 0V, 3.98 at bias)
  fixes most of this; (b) silicon area + well/guard vs MIM overlay over
  resistor grid — bbox may grow; (c) substrate noise injection into bias
  node. Hybrid MIM+MOS_b stacked in same footprint: ~2+3.9≈5.9 fF/µm²
  [E] could shrink footprint, unproven routing/well. **Safe claimed: 0;
  potential plate saving ~4,975 µm²/ch (both) if silicon voids exist.**
- **Ccomp (vo≈0.57–0.62V [M139] to vss): MOS_b candidate only.**
  Inversion NMOS at 0.62V is on the cliff (~1–2 fF, bias-sensitive) —
  reject. NMOS_b at 0.62V ≈3.87 fF/µm² [E interp], 15pF plate
  7,500→3,876 µm². vo moves in startup/overdrive recovery; C variation
  moves CMFB PM. Same silicon-area caveat. **Safe claimed: 0; potential
  ~3,624 µm²/ch plate.**
- **Cmid (mid≈1.45V to vss, if real): NMOS MOS saturated**, 10pF
  5,000→2,513 µm² plate [E]; first resolve whether Cmid exists at all.
- **MOM anywhere: 0 safe saving.** Only conceivable use: free fringe cap
  in M1–M3 routing voids under existing MIM plates as a supplement
  (~0.24 fF/µm² = +12% on a MIM footprint [E]), at coupling/antenna/
  density-DRC risk and with no LVS device to verify value — not
  recommended for any ratio/bias-critical node; possible for Cnb-class
  filtering if extraction-calibrated. Flag [U].

## 7. Retained / owed
- Cfb drawn 45 vs schem 47: reconcile (redraw 47 or re-qualify 45 with
  fold MC/PVT) — owner/design decision, not done here.
- Cmid: **must be drawn (10p) or loop redesigned** — removal FAIL [M]. Cl load-like, freeze value/source. Bootstrap 13.8pF/ch area still excluded.
- All minima in §5 are single-corner ss105 sensitivity, not PVT/MC
  qualification; fold MC tail (max 0.5451 vs 0.55) is the binding risk for
  Cfb reduction.
- MOS-cap leakage/tempco/matching, LVS 4.4 vs model 3.98 fF/µm², MIM
  option (A/B) foundry confirmation, MOM extraction calibration: [U].
- Density fill, signoff RC, EM/IR, assembly routing: unchanged from M139.
- No design change, no push. Files: REPORT.md, caps149.csv, sim149.py,
  results149.json, decks/, logs/, sim/ (raw regenerable).
