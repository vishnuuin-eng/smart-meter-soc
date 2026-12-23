# Mission025 part 2 — circuit candidates corrected (offline, 0 sims)

**Verdict: Candidate A redesigned with correct polarity and ratio as a standalone GF180
transistor subcircuit (PFET unit sources from vdd steered to dummy/L/R NMOS diode buses,
1/16 mirror sinking nd1c/nd2c, 16 nA/unit, 7.936 µA/OTA incl. dummy); static checker
ALL PASS. Mission024 Candidate B3 retired for three sign/polarity errors; corrected B′
(PTAT sink stronger-hot, re-centred, source-type guard) specified but gated on measuring
dD/dnb, whose required sign is negative (≈−5 µV/mV), opposite to mission024's prediction.
Nothing simulated, nothing adopted, production NOT approved, no push.**

## Files
- `candidate_A_trim_dac.spice` — standalone `trim_ref_shared` + `trim_dac_ota` subcircuits
  (133 instances/OTA, decoder external digital labelled).
- `candidate_A_design.md` — polarity/ratio correction, pin/current table, D sign/gain
  bounds (gm 0.6–1.0 mS ⇒ |LSB_D| 16–27 µV, range ±496…827 µV), power incl. dummy
  (28.57 µW/OTA; ×3+ref 100.5 µW, ×6+ref 186.2 µW), calibration/tester procedure, falsifiers.
- `integration_wrapper_patch.spice` — verbatim deck excerpt (ota_chop Xmnc1/2, bridge
  Xswm1n–4n, Xsrcnb/Rnb/Xdnb/Cnb/nb_dummy) + patch exposing nd1c/nd2c pins (not exposed
  in autonomy016 deck [M]) and trim instantiation; decoder truth table/interlocks.
- `candidate_B_sign_resolution.md` — nb network trace (Xsrcnb ≈12 µA, R_eq≈54 kΩ,
  nb_dummy/bias_x divergence, Cnb 10 pF vs 2 pF), slope-sign arithmetic, sink-tempco
  polarity, guard lower-bound analysis, B′ correction + falsifiers.
- `check_trim_static.py` / `checker_output.txt` — static checker (instance parse, gate
  area 324.9 µm²/OTA + 93.4 shared, current sums all 63 codes, one-hot/clamp interlock,
  no floating nodes, body ties): ALL PASS.
- `candidates025.json` — machine-readable parameters.

## Key corrections vs mission024
1. A polarity: NMOS sinks into NMOS diode inputs had no current source (KCL impossible) →
   PFET sources from vdd. A ratio: output l12 gave 1/32 (8 nA) → input m16 l6 / output
   m1 l6 = 1/16 (16 nA). A power: dummy current now counted, 7.936 µA/OTA code-independent;
   gate area honestly 324.9 µm²/OTA ⇒ layout ≈+1.29k µm² vs mission024 booking (×3+shared),
   Option-C deficit worsens accordingly, no fit claim.
2. B slope: desired ΔD +300 µV at Δnb −60 mV requires dD/dnb = −5 µV/mV; mission024's
   +5…+10 µV/mV prediction would grow the span. B sink: weaker-hot (CTAT) shunt raises nb
   (+107 mV [E]), opposite intent → PTAT sink stronger-hot (+6.7 nA/K) + 27 °C re-centring.
   B guard: diode-to-vss stack cannot hold nb up → source-type replica clamp (G1) or
   Δnb cap −40 mV (G2). R_eq corrected 20–40 kΩ → ≈54 kΩ.
