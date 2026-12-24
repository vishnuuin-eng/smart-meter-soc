# Mission034 loop A — Cl=3pF trim MC + real trim bias generator (OTA only)
ngspice-42, temp ≤105C. No push/ZIP (parent packages). Raw deleted (regenerable: run034.py, resumable cache).
Method: mission033 code formula kept (span568/LSB37.1, code from hot code0 only),
gate |mean|+3sd≤500uV and max|D|≤500uV. Tran max step 0.5n→1n (validated:
D −577.7 vs −576.6uV on ff105 nominal, Δ−1.0uV; 2n Δ−4.4, 5n Δ−20.6 rejected).

## 1) Cl=3pF + per-die trim MC (ideal nb fixture retained): PASS both corners
| corner | mean | sd | screen | max|D| | gate |
|---|---|---|---|---|---|
| ff105 trimmed n=11 | −283.0 | 10.9 | **315.6** | 298.1 | PASS |
| ff−40 trimmed n=11 | −131.1 | 29.4 | **219.2** | 188.7 | PASS |
| ff105 code0 | −587.1 | 94.9 | 871.9 | 737.6 | FAIL (untrimmed) |
Codes +4..+12 (mission033 Cl1p: −2..+6; Cl3 shifts code0 hot −219uV mean).
Trimmed span only 102–188uV (mean ~152) vs 546uV at Cl1p — Cl3 largely removes
the temp span, so the −284uV span-centering target is now conservative;
cold margin 281uV. Hot LSB still ~37uV/code (residual sd 10.9).
Nominal: ff code+8 −280.3/−128.1uV, ss code−2 −296.0/−211.5uV, tt27 code0
−365.4uV — all |D|<500. IDD 0.283–0.287mA. ss/tt logic scaled to 3.0/3.3V.

## 2) Real trim_bias_gen028 in deck: FAIL (current, temp, startup, D)
Standalone OP (Vref=1.216 ideal source labelled, bandgap not in loop;
res corner paired ff/ss/tt): servo DC point correct (vx offset −1.5mV) but
I_diode ff105 5.357uA **+30.8%**, ff−40 +14.9%, ss105 −12.8%, ss−40 **−23.4%**,
tt27 −1.3% vs 4.096uA±10% contract FAIL; hot/cold drift +13.9% vs ≤5% FAIL
(ppolyf_u_1k Rset corner ±20% + TC, as mission028 predicted). Disabled: 0uA, nb=0 PASS.
Startup tran (vdd ramp, vref ramp, enable at 51us): **oscillates/latches**,
vx final 2.40–3.29V (never settles in 200us), nb max 1.85–2.14V, IDD final
20–66uA. Two-stage loop comp placeholders insufficient; shunt cap needed
~50pF to stabilise (comp_c50p deck; 5/20pF, Miller, slow-enable, weaker CS,
vx-cap all FAIL — comp_* decks/logs).
Integrated B (Cl3, .ic=OP, seeds101–103, code from hot): oscillation diverges
in-deck (vx mean 2.46–2.93V, nb 1.18–1.53V, IDD 0.33–0.39mA); trimmed D
hot +173..+650uV screen 1151 FAIL, cold +1103..+1728uV screen 2351 FAIL.
Nominal B same failure (ff trim +579/+1743uV). gen028 NOT usable as drawn.

## 3) Iteration gen034c (trim_bias_gen034c.spice): PASS nominal/startup/current-with-trim
Changes: single-stage NMOS-pair servo (diode PMOS mirror under vx, output
pb_mir under vref; w2/l5 pair, mirror m4, resistor-fed nbias), Ccomp MOS
pfet 20x20 (~2pF), XRset ppolyf_u (low TC, 3392.9sq) + per-die Rset trim
(modelled as per-process scale from 27C OP: ff x1.219, ss x0.8125, tt x0.975).
- OP untrimmed I_diode: ff +20.8..+22.3%, ss −18.5..−19.5%, tt −2.2..−3.3%
  (temp drift ~1% — TC fixed; Rset trim mandatory for corner).
- OP trimmed I_diode: **4.059–4.108uA (−0.9..+0.3%) all ff/ss/tt × −40/27/105C**,
  vx offset ≤+0.8mV, supply incl. trim_ref_shared 12.0–16.6uA.
- Startup: settles nb 1% in 7.2–12.0us after enable (ff/ss, incl. enable-before-vref
  7.0us), final vx=1.216–1.217V; nb overshoot max 1.39–1.48V, IDD transient
  max 98uA ff (32–34uA ss) — POR blanking still required, overshoot disposition open.
- Integrated nominal C (Cl3, codes ff+8/ss−2): ff −282.1/−133.0uV,
  ss −299.1/−205.9uV, tt27 code0 −365.4uV — matches Phase A within 6uV, PASS.
  IDD 0.288–0.296mA (+~8uA vs ideal fixture). vx in-deck 1.2157–1.2169V stable.

## Honest limits / next
- C MC subset NOT run (nominal only; B subset was the MC evidence, FAIL).
  Next: C MC seeds101–111 ff hot/cold + ss MC, Rset-trim implementation
  (range ≥0.81–1.22x, step/residual, switch Ron/area), generator mismatch MC
  (pair Vos, mirror, Rset), real bandgap vref + POR/bias_valid interlock,
  nb overshoot/IDD transient disposition, layout/area (Rset strip 13.6k um2
  at w2 before trim segments; Ccomp 400um2), decoder still ideal sources,
  trim measurement assumed exact hot D. Production HOLD unchanged.
Files: run034.py, run034.out, results034.json, trim_bias_gen034c.spice,
decks/ (123), logs/ (121). Raw deleted, regenerable.
