# Mission149 — Capacitor audit, all analog blocks

Owner questions: are caps perfectly optimised per block? Which metals? Only MIM, what about MOS/MOM?
No design change, BG x2 unchanged, no push, production HOLD, 0 fully qualified.

## Answer
No. Caps are functional and several are correctly sized, but not perfectly optimised.
Many values are inherited round numbers never swept down. A few are oversized,
two PGA defects were found, and MOS/MOM safe saving today is 0.

## Totals (drawn plate, all MIM)
- BG x2: 230.6 pF, 115,318 um2 plate (16.2% of 713,763 bbox)
- PGA+Int1/Int2/COMP x3: 141,750 um2 plate (47,250/ch)
- LDO+BIAS+CLK: 21,475 um2 plate; POR zero caps
- Total plate: 278,543 um2. Plate overlays devices, so plate saving != bbox saving.

## Metals
Every drawn cap: cap_mim_2f0 MIM-B, bottom Metal4 (+CAPMK, quiet/driven net,
acts as shield from below), top FUSETOP+Metal5 (sensitive net, VIA4 sea),
2.0 fF/um2, noshield model, no shield plate above M5.
Lower-metal MIM M2-M3/M3-M4: same density, zero plate saving, more coupling
and routing blockage (was Mission120 conflict). No second MIM level in 5LM;
caps already stack over MOS/resistor fields.

## MIM vs MOS vs MOM
- MIM: 2.0 fF/um2, linear, low leakage (23 fA/20pF measured model), matching,
  overlays silicon. Keep for precision/ratio/sampling/integrator/notch/trim.
- MOS: cap_nmos/pmos_03v3 (+_b, 06v0) exist with PCell/model; measured
  3.98 fF/um2 saturated, collapses to 0.025-0.67 at 0-0.5V wrong bias;
  _b variant 3.24 @0V. Model leakage exactly 0, no tempco/mismatch:
  real leakage unproven. Consumes silicon, cannot overlay. Candidates only
  on solid-bias decap nodes (BIAS Cnb, PGA Cnb/Cbnb, COMP Ccomp _b, BG Cdec/Cpg/Cst).
  Proven safe saving today: 0 um2.
- MOM: no PDK device/model/PCell/LVS rule. Estimated 0.24-1.4 fF/um2,
  worse than MIM, eats routing, coupling risk. Reject except free fill decap.

## Oversized / testable
- PGA Cfb 45p drawn (schematic 47p defect): flat to 20p, saving 12,500/ch plate [M ss105]
- PGA Cnb/Cbnb 10p ea: tran-neutral to 2p, saving 8,000/ch, bias-noise unproven
- BG Cnt 4x20p: vout unchanged at 10p/5p, nt ripple rises; flicker retention gates 20->10p, plate -20,000, bbox ~0
- BG Cdec 20p: vout unchanged x0.25, spike rises, bbox ~0; undersized for ADC dump
- LDO Cff 10->5p improves PSRR 31.07->31.41dB, saving 2,500 plate, safest lever [M]
- LDO Cgpre 5->2.5p, BIAS Cnb 10->5p: plausible unproven, 1,250+2,500
- BG NOTCH SC caps: load-bearing, shrink shifts mean beyond 110uV trim headroom

## Correctly sized, do not shrink
BG Cgp 8p (swept, limit cycle), BG Cnb 1p (swept), Chold2, Cout140;
Int1 Cs/Cf (kT/C, SNDR margin thin), Int2 ratio, COMP buckets 1p (kick),
LDO Cc 7.5p/Cfb 8p (combo shrink fails PSRR 29.87<30), CLK Cx.

## Defects found
1. PGA Cfb schematic 47p vs drawn 45p; prior sims used 47p. 45p passes ss105 in this audit.
2. PGA Cmid 10p real, missing from layout: removal gain -4.16% FAIL, asym 21.4% FAIL.
   Must add 5,000/ch plate or redesign. Net PGA plausible saving 54,000 x3 after Cmid.

## Ranked opportunities (plate, risk)
1. LDO Cff 10->5p: 2,500, low risk, measured PSRR improves
2. PGA Cfb 45->20p + Cnb/Cbnb 10->2p, minus Cmid add: net 54,000 x3, medium, PVT/MC owed
3. BG Cnt 20->10p + NOTCH repack: bbox 20-40k est, high requal, owner said no BG changes
4. MOS decap candidates: 0 safe today, leakage/LVS/silicon-floorplan gates
5. MOM: reject

Detail: bg/REPORT.md, pga_adc/REPORT.md, ldo_por_bias_clk/REPORT.md + CSVs.
