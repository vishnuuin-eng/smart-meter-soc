# Mission049 — ADC integrators + bias generator + LDO/reference buffer (2026-12-25)
Verdict: **CONDITIONAL_PASS — Int1/Int2 + shared bias generator schematic-closed
at PVT/MC; reference buffer and LDO candidates measured but NOT closed on PPA/
stability. Retained FAILs below, none relaxed.** Production HOLD. Local only, no push.
ngspice GF180MCU sm141064, −40..+105 °C, VDD tt3.3/ss3.0/ff3.6, fs=819.2 kHz
(phi 534 ns, dead 76 ns). 215 decks / 211 logs / 127 raw CSV in this dir;
`python3 run049.py [stages]` regenerates (CACHE=1 reuses raw). Results: results.json.

## Inspected / reused (not duplicated)
ADC_SPEC/MOD2 (a1=b1=0.5 Cs=Cd=2p Cf=4p; a2=b2=0.25 Cs=Cd=0.25p Cf=1p;
Vcm1.65 DAC±0.4), REF_BUF (class-A follower rejected, divider35µA+60/30p decap
kept), bandgap/bias_gen_lp, Mission041 I_merge_GH OTA + bias fixture
(Ipb9/Inb11.5/Ipb2 6 µA diode stacks), Mission047 blockers (ADC-KICKBACK open).
No LDO existed anywhere in project — designed here as candidate [A].

## Design choices [A = assumption, not owner freeze]
- `ota_I`: I_merge_GH core with chop switches/clamps/trim REMOVED for integrator
  use (delta re-verified: follower gain est 98.0–107.0 dB, |T|=0.5 freq
  16.4–23.8 MHz, PM_T 55.0–58.3° at Cl=3p — plain core is faster/higher-PM than
  chopped I (8.46 MHz/38.9° ss105) because chop/clamp/trim loads are gone;
  do NOT cite as I_merge_GH performance).
- Real TG switches (n2/0.5 m2 + p4/0.5 m4 unit fingers), bottom-plate early
  clocks phi1e/phi2e (nb switch opens 60 ns early) — added after first pass
  showed 1.3 mV (Int1) / 5.2 mV (Int2) phi2 turn-off injection shift;
  early clock cuts it to ≤0.45 / ≤1.04 mV and coeff error ~3×.
- One shared `bias049` drives Int1+Int2 (master currents = bandgap-mirror
  fixtures, labelled). LDO [A]: 2.5 V, load 0.1–5 mA, Vref1.216 ideal fixture.

## 1) Integrators — PASS (schematic, PVT)
Alternating-DAC bounded-step method, settled = phi1-end held value,
residual = phi2-end vs dead-time-end (injection+settling tail).
| case | a coeff | b coeff | resid max | IDD |
|---|---|---|---|---|
| Int1 Vin+201mV | 0.49944–0.50024 | 0.49977–0.50003 | 455 µV | 0.124 mA |
| Int1 Vin+160mV (PGA×8 of 20mV) | 0.49958–0.50022 | 0.49982–0.50002 | 448 µV | 0.124 mA |
| Int2 x1+450mV | 0.24970–0.25053 | 0.24995–0.25021 | 1041 µV (ss105) | 0.124 mA |
Coeff error ≤0.11% Int1 / ≤0.21% Int2 all corners; settling complete by
~290 ns into phi2 (<20 µV movement 900→1140 ns tt) — residual is switch
injection, not OTA dynamics. Output ranges Int1 1.53–2.25 V, Int2 1.66–2.34 V
(no clipping; CM≤1.70 freeze respected, Vcm=1.65).
Offset drift (Vin=Vdac=Vcm): Int1 −0.017..+0.059 mV/cycle PASS;
**Int2 ff +0.221/+0.237 mV/cycle FAIL retained** (tt/ss ≤0.068) — charge
injection into 0.25p/1p caps at ff; needs smaller Int2 switches/dummies or
larger Int2 caps (area/kT-C trade, next iteration). Int2 offset is
loop-shaped (2nd integrator) so SNDR impact is second-order, not zero.
Cascade Int1→Int2 (tt/ss105/ff−40): out2 steps sane, resid ≤681 µV,
out1 phi1 droop ≤0.38 mV, IDD total 0.217 mA (2 OTA + shared bias).
MC mismatch (par=m corrected): Int1 tt n=15 b=0.50001 σ0.000006,
Vos_eff σ1.47 mV; ss105 n=11 b=0.49982 σ0.000020, Vos_eff σ1.67 mV,
resid 454±43 µV. a-coeff σ0.0036–0.0042 is offset, not cap mismatch
(caps ideal in deck — cap mismatch NOT modelled, labelled).

## 2) Bias generator — PASS (bandgap-fed); resistor-fed REJECTED
Shared bias049, replica tail/fold devices: Itail 72.0–73.4 µA (±1% PVT),
Ifold 46.0–46.1 µA, all 5 corners. Master ±20% → Itail ∓/+20% linear
(57.6–88.1 µA), follower Vos ≤0.18 mV — no cliff. Startup: VDD ramp
1 µs and 20 µs, tt/ss/ff: locks, no latch, IDD peak ≈ final (≤125.1 µA
for 1 OTA+bias), pb_tail final = OP value. MC: Itail σ0.95 µA tt n=15 /
σ0.91 ss105 n=11 (1.3%), Ifold σ≤0.24 µA, OTA Vos σ0.60/0.53 mV.
Resistor-fed variant FAIL: Itail 116–176 µA PVT, follower Vos up to
+814 mV ff (nb_cascn replica collapses) — bandgap-fed master is mandatory,
consistent with bandgap.spice architecture. Master-current absolute
accuracy itself (bandgap PTAT/resistor trim) NOT re-verified here [fixture].

## 3) Reference buffer — divider retained; follower best buffer, PPA FAIL
Kickback TB: 1 pF cap charged ±0.8 V slammed onto Vcm node (800 fC ≈1.2×
real 650 fC dump), err at +381 ns decision instant:
- Divider 35 µA + 60 pF (incumbent): peak 14.1 mV, err381 4.39 mV tt/ss.
- OTA-I follower k=0.5 bias + 10 pF: err381 ≤0.013 mV, IDD 62 µA/buffer.
  k=0.25: err381 −2.03/+0.03 mV asymmetric, 31 µA. k=1: ~0 mV, 124 µA.
- Boosted (error amp + PMOS pass + NMOS sink): cc5/isink100 err381 ≤0.33 mV
  but IDD 347 µA; isink30 cc≤2 rings (±180 mV ss105) FAIL. REJECTED on PPA.
Verdict: buffer wins transient by >300× but 3 buffers ≥93 µA (k0.25) vs
divider 35 µA total for all 3 nodes. **Keep divider+decap** unless decap
area (60+30+30 pF MOS ≈0.024 mm² [E]) is worth >58 µA. ADC-KICKBACK
blocker stays CONDITIONAL: divider err381 4.4 mV in this TB vs <1 mV
median in-modulator (MOD2) — TB is worst-case single slam, labelled.

## 4) LDO candidate — DC PASS, stability/PSRR FAIL retained
ldo049 (OTA-I error amp ks0.25 + PMOS pass 500/0.5 + divider 1.05M/1M):
Vout 2.4928 V all corners, load 0.1–5 mA (Δ≤32 µV), dropout: regulates
at VDD=2.6 V/5 mA (2.4927 V). PSRR 85.2 dB@100 Hz tt / 83.4 ss105,
45.2/43.4 dB@10 kHz, **−2.9/−12.3 dB@819 kHz FAIL** (peaking).
Load step 0.1→5 mA/100 ns: v1 rings/relaxation-oscillates all Cout/Cc
tried (overshoot to 2.99 V); v3 (+PMOS source-follower gate buffer,
ks1, Cc2p, ibuf100 µA, Cout10 nF): droop 131 mV, overshoot 120 mV,
err@10 µs 1.6 mV ss105 — settles but quiescent ≈227 µA and needs
external 10 nF. **Not closed**: needs compensation redesign (dominant-pole
error amp / ESR-zero) + a real load spec from owner before more iteration.

## 5) PPA / area [E estimates labelled]
IDD: Int1+Int2+shared bias 0.217 mA @3.3 V ≈0.72 mW (cascade measured);
+divider ref 35 µA; LDO quiescent 227 µA if adopted (excl. load).
Gate area: OTA core 2,320 µm² ×2, bias diodes 270 µm², switches ~200 µm²;
caps Int1 8 pF + Int2 1.5 pF MIM@1 fF/µm² ≈9,500 µm² [E]; decap 120 pF
MOS ≈0.024 mm² [E]; LDO pass gate 250 µm² + Cc. Layout: unit-finger
arrays exist for OTA core (Mission033/034); **DRC/LVS/PEX for new blocks
NOT_RUN** — schematic not fully closed (Int2 ff offset, LDO, refbuf PPA),
so physical iteration would be premature per mission instruction.

## Retained FAILs / next
1. Int2 ff offset drift 0.24 mV/cyc — shrink Int2 switches / dummy / cap upsize.
2. LDO HF PSRR + load transient — compensation redesign; owner load spec.
3. Refbuf PPA — divider retained; revisit only with decap-area budget.
4. Cap mismatch, tran-noise/SNDR of full loop, PGA LPF/SC interface: NOT_RUN
   (pending PGA freeze); 20 mV path via PGA×8 Int1 step verified only.
5. Bandgap master absolute accuracy + POR/bias_valid: unchanged, reserved.
Files: blocks049.spice, run049.py, results.json, decks/ logs/ raw/.
No push, no ZIP (parent). Production HOLD.
