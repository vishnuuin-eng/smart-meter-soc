# Mission132a POR bottom-up layout (GF180MCU 5LM)

NO PUSH, production HOLD, AFE not closed, 0 fully qualified.
POR42 not executed (owner-reserved). Gates ≤105°C.

## Schematic (exact sizes, unchanged)
POR132 ports `vdd vss vref nt1 por_out bo_valid` =
por091_cmp (mission091) + brownout093 unmasked (mission093;
masked variant rejected in Mission093). bias_valid FSM094 is
RTL/digital, excluded from this analog layout.
Internal nets prefixed p_/b_ in layout/augmented netlist.

## Layout craft
- POR pair unit W2 L8: Xa 1 finger at centroid of Xb 8 fingers,
  sequence B B B B A B B B B + dummies; B fingers symmetric about
  A, so B centroid = A position (ratio-8 intentional offset kept).
- Brownout pair W8 L4 = 4×W2 each, ABBAABBA common centroid.
- Mirror loads W5 L4 = 2×W2.5 each, ABBA. True shared-diffusion
  fingering (Mission128/131 finger_row), dummy fingers tied to
  bulk rail, well taps, perimeter p+ guard ring tied vss,
  east M4 spine, M3 strip buses / M2 verticals.
- Inverter NMOS W12 L1 = 4×W3; PMOS W0.5 L10 single finger
  (strap-drop variant, no bottom gate head — DRC-driven);
  hys NMOS W2 L1 single + dummies.
- Resistors ppolyf_u_3k W1 bulk vss, unit segments + dummy
  segment both ends of every column, serpentine M1:
  p_hys 2000u = 4 col × 20 × L25; b_hys 1000u = 2 × 20 × L25;
  divider exact: b_div1 595u = 10×59.5, b_div2 405u = 10×40.5
  (equal segment count/pitch/centroid-y, total L ratio 595:405
  exact); tails 300u = 10×30 each. No MIM caps in this block.
- Signal flow bottom→top: RHYS → RDIVTAIL → pair+mirror →
  hys+inverter → por_out/bo_valid east spine.

## Result
- BBox 229.6 × 162.0 µm, area 37,195 µm², AR 1.417.
- Coverage/max-100µm-window: COMP 5.43/9.88%, POLY 16.69/26.69%,
  M1 9.36/10.66%, M2 2.66/4.10%, M3 5.58/6.97%, M4 0.77/2.32%,
  M5 0/0% (no M5 used; density fill owed).
- DRC (variant D): geometry 0. Remaining 8 = density/fill only:
  DCF.1a, DCF.1b, M1.4, M2.4, M3.4, M4.4, M5.4, MT.3 (1 each).
- LVS deep 5LM (mim B/2, poly_res 3k, combine): netlists match.
  Augmented = as-laid incl. dummies (MOS dummy aggregation,
  resistor column chunks + dummy segments, bulk vss for _3k).

## Sim (ngspice, anchor vs PEX-est [E lumped caps])
PEX-est caps [E] 50–100 fF/net from layout wire lengths
(~0.2 fF/µm, see sim132.py PEXCAPS); Magic PEX not run.
Caps are DC-inert: DC anchor = PEX-est exactly (labelled, not
a parasitic signoff). Tran ramp shows the cap effect.

| corner | por assert Δ | por deassert Δ | por hyst | bo up | bo dn | bo hyst | Idd |
|---|---|---|---|---|---|---|---|
| tt27 | 309.0 mV | 281.2 mV | 27.8 mV | 3.003 V | 2.915 V | 87.6 mV | 3.59 µA |
| ss105 | 343.0 mV | 309.3 mV | 33.7 mV | 3.003 V | 2.895 V | 107.7 mV | 3.11 µA |
| ff-40 | 285.0 mV | 261.2 mV | 23.8 mV | 3.003 V | 2.933 V | 69.7 mV | 4.41 µA |

vref=1.216 V fixed, por trip at por_out=1.65 V, bo trip at
bo_valid=vdd/2, Idd at vdd=3.3, nt1=0.71.
Tran tt27: nt1 ramp 1.216→0.5 V/200 µs assert 89.2 µs anchor
(Δ319 mV) vs 90.9 µs PEX-est (Δ326 mV); vdd ramp 2.5→3.6 V/
200 µs assert at 3.020 V anchor vs 3.029 V PEX-est
(+1.7 µs cap delay both, ramp-rate referred, not DC shift).

Vs Mission091/093 reported (not a formal gate):
- por trip Δ 239–458 mV: PASS (285–343 assert).
- por hyst 25–30 mV: tt27 PASS 27.8; ss105 33.7 / ff-40 23.8
  outside that range (corner spread, reported honestly).
- bo trip_up 3.024–3.036 V: measured 3.003 V all corners,
  BELOW range. Note vref/0.405 = 3.0025 V exactly at fixed
  vref=1.216, so this is ratio-exact under this testbench
  definition; ref range presumably used BG vref/trip definition
  differing from fixed-1.216/vdd/2 here. Not tuned away.
- bo trip_dn 2.882–2.922 V: tt/ss in range, ff-40 2.933 above.
- bo hyst 102–155 mV: measured 69.7–107.7, below except ss105.

## Retained limits
Density/fill owed (8 DRC density items, M5 empty, NE MOS
field empty), no Magic/signoff PEX (lumped [E] only), no MC/
mismatch, no POR42/startup transient with real BG, nt1 export
from BG core still owed at integration, bias_valid FSM094
digital excluded, EM/IR not run (µA currents), owner craft
accept/reject pending on drawing. Production HOLD.

## Files
gen132.py (rerunnable, klayout030-venv python), por132.gds,
por132_augmented.spice, drc132.log/.lyrdb, lvs132.log/.lvsdb,
extracted132.cir, info132.json, draw132.py,
por132_nofill.png/.svg (also ~/workspace/por132_nofill.png),
sim132.py, sim/ decks+csv+logs+results132.json,
run_verify132.sh, probe132.py (PASS), MANIFEST.sha256.
