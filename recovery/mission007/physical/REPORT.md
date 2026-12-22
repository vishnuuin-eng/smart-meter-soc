# Mission007-B — physical reference integration + reliability envelope

**Verdict: CONDITIONAL_PASS for layout + ratio-track bias block.
Three real cells laid out, Magic DRC 0 (hier+flat) and netgen LVS
PASS (unique) on all three; combined schematic/cap-PEX/R-PEX sim
err +0.149/+0.120/+0.238 %, Rout 4.71/4.71/4.53 MΩ, Igen/Iref
1.248. Servo opamp, bandgap and trim switches are NOT laid out
(ideal behavioral servo in sim only) — precisely listed under
"Remains". KLayout foundry DRC stays BLOCKED. No git push, no
other mission007 subdirs touched.**

Base: mission006 two-row cascode (3,560 µm², R-PEX err +0.297 %,
Rout 1,066 kΩ at Igen=Iref=100 µA) + its two recommendations:
ratio-track Igen at 1.10–1.25×Iref and GEN-split. Both are now
physical. Targets unchanged: |err|≤2 % @400 µA/1.65 V,
Rout≥500 kΩ, Vov≤300 mV.

## 1. Layout cells (`src/gen_ref_bias.py`, `src/run_layout.sh`)

| Cell | Contents | GDS bbox µm | GDS area µm² | Magic DRC | LVS |
|---|---|---|---|---|---|
| `ws_cascode_gensplit` | two-row W40/L1.5 cascode 1:4, **GEN-split 4×W2.5/L1.5 at four corners** (former dummy slots, total W10), centre dummies 2×W10 | −2..106.2 × −0.3..32.3 | **3,527** | 0/0 | PASS unique, 46 dev |
| `pmirror_ratio` | **ratio-track PMOS mirror REF4:TOP4:GEN5**, unit pfet W10/L2, 4 dummies, mirror-symmetric common centroid | −2..85 × −0.34..18.1 | **1,604** | 0/0 | PASS unique, 17 dev |
| `rset_snake` | **ppolyf_u Rset** w4 snake nx4, seg l36.7 µm calibrated (bend: seg34.25→extr127.24 µm, seg36.9→137.84 µm), extracted r_length **137.04 µm**, R≈12.18 kΩ | −2..21 × −3.5..39.59 | **991** | 0/0 | PASS unique |
| total | | | **6,123** | | |

- GEN-split: every device type centroid now exactly (52.3, 16.0) µm
  (GEN previously cy offset −10.25 µm, dummy asymmetric); GEN drain
  stub current 100→31.25 µA per finger/via set (at Igen=125 µA).
  Two layout defects found+fixed by LVS during bring-up, preserved
  in generator comments: row1 GEN strap reaching gate strip
  (VB–VSS short) and gate strap on wrong polycontact band
  (floating gate).
- PMOS mirror: all type centroids cx=41.95 µm exact; sequence
  `D GEN TOP REF REF TOP GEN D GEN D GEN TOP REF REF TOP GEN D`.
  L2 chosen over L4: measured servo err +0.09 % class at L2 in
  sizing sweep, half the pitch/area, better PG headroom
  (PG=1.93 V tt). Pins VDD PG X TOP VB; X = servo/Rset node.
- Rset: Vref/Rset = 1.2162/12.18 k ≈ 99.9 µA REF branch. Guard/
  substrate ring tied to VSS; X/VSS buses below cell.
- PEX (fresh Magic session, extresist): cascode cap 278 fF /
  R-PEX 246 R; pmirror cap 199 fF / R-PEX 66 R; rset cap 3.9 fF.
  Extracted bodies converted to physical units before sim
  (`.option scale=5n` breaks resistor terminal model by +1.5 %
  and MC area — measured, documented in `sim_ref_bias.py`;
  floating VSUBS tied to VSS, singular-matrix otherwise).
- **KLayout foundry DRC: BLOCKED** (deck/tool mismatch,
  mission005/006; no install authorized). Magic DRC 0 ≠ foundry
  signoff. GDS readback via klayout.db only
  (`results/gds_readback.json`, sha256 per cell in results.json).

## 2. Combined electrical sim (`src/sim_ref_bias.py`, decks/logs retained)

Ideal servo: behavioral clamp PG=1.93+0.6·tanh(50·(X−Vref)/0.6),
Vref=1.2162 V fixed. This verifies ratio/Rset/cascode integration,
**not** a real opamp (offset/gain/stability/startup NOT_RUN).

Nominal tt/27 °C, VDD 3.3 V, Vout 1.65 V:

| Body | Iout err % | Rout secant kΩ | Iref(TOP) µA | Igen(VB) µA | ratio | IX µA | Vb V | IDD µA |
|---|---|---|---|---|---|---|---|---|
| schematic | +0.149 | 4,708 | 100.10 | 124.92 | 1.248 | 99.93 | 1.212 | 325.0 |
| cap-PEX | +0.120 | 4,708 | 100.08 | 124.88 | 1.248 | 99.90 | 1.212 | 324.9 |
| R-PEX | +0.238 | 4,526 | 100.08 | 124.93 | 1.248 | 99.90 | 1.215 | 324.9 |

Rout 4.3× the mission006 Igen=Iref value (overbias working as
screened); compliance Rout≥500 kΩ from Vout≥0.50 V tt (was
0.65 V), comp98 0.35 V, err@Vout2.5 V +0.26…+0.35 %.
Power: IDD 325 µA × 3.3 V ≈ 1.07 mW for bias+mirror+REF
(excl. servo/bandgap, excl. 400 µA output branch load).

PVT schematic, resistor trimmed at tt (res_typical), 9 corner/T:
err **−1.08…+0.72 %**, Rout **4.04–5.26 MΩ**, ratio 1.247–1.248
at every point, Vov,bottom max **282 mV at ss/125 °C** (18 mV
margin, vs 5 mV at Igen=100 µA extracted in mission006).
Supply tt: 3.0 V err −0.37 %, 3.6 V +0.67 % (Vref fixed;
bandgap line ±0.42 % from mission006 adds on top).
Mismatch MC schematic MOS-only n=30: σ=0.572 %, mean err +0.17 %,
mean+3σ ≈ +1.89 % — inside ±2 % but thin; resistor MC params are
zero placeholders in this PDK, so resistor mismatch is unmodelled.
Untrimmed Rset corner: ss err **−16.7 %**, ff **+25.3 %** —
**absolute accuracy FAILS without trim**, as mission006 predicted.
Vref ±1 % → err −0.85/+1.15 %. Rset length ±20 % → err
+24.9/−16.4 % (trim must absorb this range).
Startup, ideal servo only: VDD ramp 1/10/100 µs, Iout settles
≈ at ramp end, VB max 1.212 V, no overshoot, IDD max 0.325 mA.
Real servo/bandgap startup is NOT_RUN — do not cite as POR evidence.

## 3. Reliability / operating envelope

| Item | Evidence | Class |
|---|---|---|
| Supply 3.0–3.6 V, temp −40…125 °C, tt/ss/ff (trimmed R) | err/Rout/ratio above | VERIFIED (schem) |
| Post-layout tt schem/cap/R-PEX | +0.149/+0.120/+0.238 %, Rout≥4.53 MΩ | VERIFIED |
| Output compliance | Rout≥500 kΩ Vout≥0.50 V tt; comp98 0.35 V | VERIFIED (tt) |
| Vov margin | bottom ≤282 mV ss125; cascode 209.6 mV tt | VERIFIED (schem) |
| Bottom saturation margin | negative, wide-swing by design (MIDR 0.238 V tt) | FAILED-by-design, retained |
| Mismatch | σ0.572 % n30 MOS-only, mean+3σ +1.89 % | VERIFIED (schem, thin) |
| Absolute err untrimmed | −16.7/+25.3 % R corner | FAILED — trim mandatory |
| Current density screening | OUT bus 0.667, VDD bus 0.542, VB 0.208, TOP 0.167 mA/µm-width (0.6 µm buses); finger/via ≤31.25 µA | ESTIMATED (arithmetic) |
| Startup | ideal-servo tran only | ESTIMATED |
| Servo opamp offset/gain/stability, bandgap drive, POR | — | NOT_RUN |
| Trim switches/range/step, top-level abutment/ESD | — | NOT_RUN |
| Noise/PSRR, gradient, aging, self-heating, EM/latchup/antenna/density | — | NOT_RUN |
| KLayout foundry DRC; foundry EM/reliability limits | deck/tool mismatch | BLOCKED |

## 4. Remains (precisely what is not done)

1. Servo opamp: transistor design + layout; offset budget
   1 mV at X ≈ 0.082 % Iref; stability into PG node cap
   (pmirror PG caps ~40 fF extracted + routing); startup/POR.
2. Bandgap integration: Vref is hi-Z (mission006, −7.7 %/µA
   load est.) — buffer/servo input loading + layout.
3. Rset trim: range covering untrimmed −16.7/+25.3 % err,
   step ≤0.25 % target; trim taps/switches not laid out
   (snake is a single device; segmented variant would be needed).
4. Top-level floorplan: abutment routing TOP/VB/X/VDD/VSS
   between the three cells, guard-ring continuity, ESD/pins.
   Cells are verified standalone + combined at extracted-netlist
   level, not as one routed top cell.
5. KLayout foundry DRC after owner-approved install; EM signoff
   needs foundry limits. Post-layout PVT/MC, noise/PSRR.

Files: `src/gen_ref_bias.py`, `src/run_layout.sh`,
`src/sim_ref_bias.py`, `results/*.gds` (+mag/ext/lvs/pex spice,
model.json, gds_readback.json), `decks/`, `logs/`,
`sim_results.json`, `results.json`, this REPORT.
Replay: `bash src/run_layout.sh && python3 src/sim_ref_bias.py`.
