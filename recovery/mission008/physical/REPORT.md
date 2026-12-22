# MISSION008 slice B — physical servo/trim cells + integrated qualification + diff-pair layout

**Verdict: CONDITIONAL_PASS.** All five new GF180MCU cells are Magic DRC 0
(hierarchical + flat), netgen LVS PASS unique, with cap-PEX and R-PEX.
Integrated extracted simulation (Mission007 cascode + pmirror with the new
servo / compensation / trim / clamp cells) holds one-point-trim current error
within ±2% over tt/ss/ff × −40/27/125 °C, starts cleanly, and the standalone
diff pair matches schematic post-layout. Conditional because KLayout foundry
DRC remains BLOCKED, the bandgap is not laid out (ideal Vref), there is no
top-level abutment/routing between cells yet, and mismatch MC / noise / PSRR /
loop phase margin were not run. Production adoption is not approved.

## Cells

| Cell | Sizing / function | GDS area (µm²) | Magic DRC hier+flat | netgen LVS | PEX |
|---|---|---:|---|---|---|
| `servo_amp` | NMOS-input diff pair M1/M2 W20/L2 (common-centroid), PMOS mirror load M3/M4 W20/L4, tail W10/L1.5 gate = TOP node | 1501.4 | 0 / 0 | PASS unique | cap 15 caps 130.5 fF; R 32 res |
| `comp_rc` | Miller compensation PG→X: MIM cap 32×32 µm ≈2.05 pF series ppolyf_u_1k ≈50 kΩ | 2183.6 | 0 / 0 | PASS unique | cap 5 caps 40.6 fF + MIM device |
| `trim_rset` | Segmented Rset: base 0.80×Rnom + binary bypass segments 32/16/8/4/2/1/0.5 % of Rnom, NMOS switches W60/L0.5 (Ron ≈40 Ω) | 9050.3 | 0 / 0 | PASS unique | cap 22 caps 289.0 fF; R 222 res |
| `clamp_valid` | Bias-valid detector (trip ≈1.05 V at X) + keeper latch + PG clamp kickstart through 50 kΩ; DETSW disconnects detector after VALID | 1681.0 | 0 / 0 | PASS unique | cap 15 caps 108.0 fF; R 62 res |
| `diffpair_nmos` | Standalone NMOS diff pair, same pair/load sizing as servo, tail W20/L1.5 | 1501.4 | 0 / 0 | PASS unique | cap 15 caps 133.9 fF; R 36 res |

New-cell total 15,917.7 µm²; product cells excluding the standalone diff pair
14,416.3 µm²; plus Mission007 cascode (3,527.3) + pmirror (1,604.3) gives an
integrated product estimate of **19,547.9 µm²** as a sum of cell GDS bboxes.
No top-level floorplan/abutment exists yet. The trim cell dominates area and
is uncompacted — floorplan compaction is the next PPA lever.

Design notes:

- Servo polarity: X up → PG up → REF PMOS current down (negative feedback).
  NMOS input chosen because a PMOS input cannot drive PG ≈1.93 V from
  Vcm ≈1.22 V. Tail gate ties to the cascode TOP node, which tracks Vth.
- Trim range 0.80–1.435×Rnom covers the Mission007 design range 0.80–1.30×.
  Fine segment S05 extracts at the 1.0 µm minimum straight length, so its
  effective step is 0.73 % instead of 0.5 %; the code gap straddling zero
  error is 0.61–0.87 % depending on corner (worst-case quantization ≈±0.44 %).
- The clamp kickstarts the mirror/servo tail (which otherwise deadlocks with
  PG = VDD) and releases once X is valid. The detector's static crowbar
  current was measured at 109 µA; DETSW disconnects it after VALID asserts
  and the keeper holds VALID_N, cutting integrated IDD from 452.8 µA to
  343.6 µA at nominal code, tt/27 °C, cap-PEX.

## Integrated extracted qualification

Deck: Mission007 `ws_cascode_gensplit` + `pmirror_ratio` plus Mission008
`servo_amp`, `comp_rc`, `trim_rset`, `clamp_valid`, extracted bodies
(schematic / cap-PEX / R-PEX), Vref ideal 1.2162 V (bandgap not laid out),
OUT = 1.65 V, target Iout = 400 µA.

Nominal code (1010111) tt/27 °C: error −1.761 % schematic and cap-PEX,
−1.727 % R-PEX; Rout (secant 1.4–1.9 V) 4.70 MΩ cap, 4.52 MΩ R-PEX;
X − Vref = −0.34 mV; IDD 343.6 µA cap / 344.1 µA R-PEX (excl. OUT load).

Exhaustive 128-code trim search at 27 °C (schematic body, correlated
MOS+resistor corners), then best code held over temperature (cap-PEX):

| Corner | Nominal-code err | Best code | Best err 27 °C | PVT err −40/27/125 °C (cap) | R-PEX err 27 °C | Rout cap / R-PEX |
|---|---:|---|---:|---|---:|---|
| tt | −1.76 % | 1011011 | +0.182 % | −0.510 / +0.182 / +0.098 % | +0.217 % | 4.71 / 4.53 MΩ |
| ss | −17.97 % | 1111100 | −0.183 % | −0.804 / −0.183 / −0.375 % | −0.181 % | 5.03 / 4.84 MΩ |
| ff | +22.38 % | 0101001 | +0.004 % | −0.864 / +0.004 / +0.175 % | +0.044 % | 4.46 / 4.28 MΩ |

**Trim accuracy vs ±2 %: PASS** — worst PVT error −0.864 % (ff/−40 °C),
best-code residual at 27 °C ≤0.183 %. Untrimmed nominal-code error at ss/ff
(−18 % / +22 %) confirms trim is mandatory, consistent with Mission007.
Supply sensitivity tt best code: +0.206 % at 3.0 V, +0.164 % at 3.6 V.

Startup (cap-PEX, tt, best code, VDD+Vref ramped together):

| Ramp | Peak Iout | Peak/final | Settle to ±2 % | VALID assert | Max X |
|---:|---:|---:|---:|---:|---:|
| 1 µs | 402.6 µA | 1.005 | 1.01 µs | 0.56 µs | 1.239 V |
| 20 µs | 400.8 µA | 1.000 | 19.68 µs | 10.02 µs | 1.217 V |
| 100 µs | 400.7 µA | 1.000 | 98.06 µs | 50.06 µs | 1.216 V |

No overshoot problem: peak/final ≤1.005 versus 5.9–9.2× reported for the
Mission007/ref servo without this clamp. Final Iout 400.7 µA in all ramps.

## Diff-pair post-layout compare

Vcm = 1.65 V, VBTAIL = 0.95 V, Cload = 1 pF:

| Body | OUT (V) | gm total (µS) | Rout (kΩ) | AC gain @1 Hz | IDD (µA) |
|---|---:|---:|---:|---:|---:|
| Schematic | 1.75216 | 304.85 | 1403.1 | 427.33 (52.62 dB) | 78.06 |
| Cap-PEX | 1.75216 | 304.85 | 1403.1 | 427.33 (52.62 dB) | 78.06 |
| R-PEX | 1.74898 | 304.62 | 1405.6 | 427.40 (52.62 dB) | 77.94 |

Post-layout deltas are negligible (R-PEX OUT −3.2 mV, gm −0.08 %, IDD −0.15 %).

## Measurement correction (important)

Extracted `ad/as/pd/ps` are in scale units and must be converted
(pd/ps ×0.005, ad/as ×0.005²) along with w/l. The first integrated runs did
not convert them: `pd=4.176m` inflated junction capacitances ~200×, producing
a fake ~250 Hz diff-pair pole and a fake servo-loop oscillation / startup
latch-off. After correction the loop is stable for every compensation value
swept (C 0.1–20 pF × R 0–50 kΩ, schematic step response) and startup is clean
as tabulated above. DC trim/PVT numbers were unaffected. The parser fix is in
`src/sim_integrated.py`; Mission007's parser has the same omission, so any
Mission007 AC/transient conclusions drawn from extracted bodies should be
re-checked before reuse.

## KLayout foundry DRC — BLOCKED

- Tool: KLayout 0.28.16 (`/usr/bin/klayout`), no install attempted
  (owner-gated).
- Deck: `~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc`,
  sha256 `a2c8ad1def424dce84acdba01774da047d4faff413260fe0f466836da1caf7c1`.
- Command: `klayout -b -r …/gf180mcu.drc -rd input=$PWD/results/servo_amp.gds
  -rd report=$PWD/logs/klayout_servo_amp.lyrdb -rd run_mode=flat -rd threads=1
  -rd workers=1` → exit 1.
- Error: `undefined method 'evaluate_nets' for RuleFramework::DeckEnv` at the
  antenna deck (`ANT.16_i_ANT.2`, gf180mcu.drc:190) — deck/tool mismatch, same
  class as Mission006. Log: `logs/klayout_servo_amp.log`.
- Magic DRC 0 is not foundry signoff.

## Remains / honest limits

- Bandgap not laid out: Vref is ideal; hi-Z source loading (~93.8 kΩ from
  Mission007/ref) is not included.
- No top-level abutment/routing between cells: integration is at
  extracted-netlist level; inter-cell interconnect parasitics are absent.
- Mismatch Monte Carlo post-trim not run; servo offset sensitivity
  (0.082 %/mV, Mission007/ref) not re-qualified with layout mismatch.
- Noise, PSRR, and loop phase margin not run; stability evidence is
  step/startup transient only.
- Antenna / density / latchup / EM / aging not run; KLayout BLOCKED above.
- Trim cell area (9,050 µm²) uncompacted.
- Production adoption, freeze, and tapeout remain owner-gated and unapproved.

## Replay

```bash
bash src/run_layout.sh        # Magic gen + DRC hier/flat + GDS + netgen LVS + cap/R PEX, 5 cells
python3 src/sim_integrated.py # integrated qualification + diffpair compare -> sim_results.json
```

## Files

- `src/gen_servo_trim.py`, `src/run_layout.sh`, `src/sim_integrated.py`
- `results/<cell>.{gds,mag,_flat.mag,_lvs.spice,_hier.spice,_cap_pex.spice,_r_pex.spice}`,
  `results/schematic_<cell>.spice`, `results/gen_<cell>.tcl`,
  `results/model.json`, `results/gds_readback.json`
- `decks/` (sim decks, trim sweep CSVs, tran/AC data), `logs/` (Magic/LVS/PEX/
  ngspice/KLayout logs)
- `sim_results.json`, `results.json`, this report
