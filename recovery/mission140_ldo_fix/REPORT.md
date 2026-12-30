# Mission140A LDO fix — na short + PSRR (cap addition + shielding)
2026-12-29 GF180MCU 3.3V, gates <=105C, cold -40C. NO PUSH,
production HOLD, AFE not closed, **0 fully qualified**.
Drawing (no fills): ldo140_nofill.png/.svg, also
~/workspace/ldo140_nofill.png (verified exists, 54,918 B).
[M]=measured ngspice/DRC/LVS, [E]=estimate/method, [U]=unverified.

## Verdict
Both Mission139 LDO FAILs fixed in layout+compensation, verified
with fresh Magic PEX re-extraction (not 139 caps):
1. **na short FIXED** [M]: ota cascode na->na2, attenuator na
   separate. As-drawn (=intent now) OP 9/9 no latch, startup
   tt27/ss105/ff-40 starts il0.1m+il5m.
2. **PSRRmin PASS 9/9** [M sim, E lumped caps]: worst ss-40
   **31.07 dB** vs 30 dB gate il5m (139: 27.00 FAIL); tt27 33.41
   (139: 30.26), ss105 31.60 (139: 29.27). No peaking
   (vm(out) max = -PSRRmin, all negative).
Failures retired: 2 (LDO na short, LDO PSRR). BG clock-injection
FAIL (139 #2) is the parallel BG slice, not this one.

## What changed (gen140_ldo.py from gen136, old missions untouched)
- **na2 rename**: ERRNC mnc1 drain, ERRPM mpc1/mpc2 gate node
  na->na2. Attenuator/comparator na unchanged. Augmented +
  extracted netlists show NA and NA2 as separate nets.
- **Same-name audit** `audit_netnames140.py`: ota_I internal
  {na,nb,nd1a,nd1b,nd2a,nd2b,no,nt} vs ldo internal shared names
  {na,nb} — both renamed in layout (na2, nb2 pre-existing).
  PASS on 140; **negative control FAILs on Mission136**
  (collision + augmented short detected), so the audit catches
  the 139 class. Note: layout merges ota nd1b/nd2b into
  nd1a/nd2a (schematic 0.01ohm links) — pre-existing, unchanged.
  Audit owed on other blocks (139 retained item).
- **Shielding / separation (spine)**: explicit trunk order
  west->east `fb | VSS | ga | VSS-shield | gcm vref nd1a nd2a
  na2 na nb pb_tail pb_fold nb_cascn gc ns gp gdrv cout2 mid |
  VSS-shield | gpass gpre out body vsw vpre vdd` (28 tracks,
  was 21 shared). fb/ga flanked by VSS M4 shield trunks tied
  top+bottom (M3 bars, VIA3); supplies clustered far east,
  fb-vdd trunk separation 0.8um (adjacent, 136) -> 21.6um.
  fb/ga cap-drop M5 routes shortened (west trunks).
  Channel (M3 bus) track order unchanged — shielding there is
  NOT claimed [U residual coupling, PEX includes it].
- **Cap addition (owner direction)**: Cc 6->**7.5pF** (+Cc3
  50x15 east top slot), Cfb 6->**8pF** (+Cfb3 50x20 over MEGA
  field, bottom plate out shields fb top plate). Cff unchanged
  10pF (sweep: increasing Cff *hurts* PSRRmin).
- **Rz 100k->50k** (ppolyf_u, 5 seg x28.575um, extracted
  50,006 ohm): sweep-justified below; cap-only could not reach
  gate. Same resistor type/TC class, shorter segments.

## Cap/Rz sweep justification [M, 139 PEX caps, il5m, 5 corners]
Worst-corner PSRRmin (ss-40): base 27.00; cc8 27.28; cfb8
27.65; cc8+cfb8 27.87; cc10+cfb10+cff14 27.79; fb-shunt6p
28.04; ga-shunt6p 29.30; cff14 26.45 (hurts); **rz50k 30.50;
cc8+cfb8+rz50k 32.33**. Cap addition alone leaves ~2dB gap
even before PEX change; Rz is the dominant lever (Miller zero
1/(2pi Rz Cc) 265k->424kHz at Cc7.5p). Chosen Cc7.5/Cfb8/
Rz50k = owner cap addition + Rz, margin for re-PEX.
Files: sim/sweep139pex.json, sim/sweep139pex_rz.json.
Stability check: load step 0.1<->5mA PEX140 dip -5.6..-10.0mV,
overshoot +4.2..+7.2mV, ring <=17uVpp (tt27/ss105/ss-40) [M];
il10m PSRRmin tt27 31.91 / ss105 30.51 dB [M]; il0.1m
39.82/38.21 dB. Cout variation / loop PM not swept [U retained].

## DRC / LVS [M] verbatim
Foundry DRC variant D: `DRC RESULT: FAILURE (17 violation(s))`
— all density: DCF.1a x9, DCF.1b, PL.8, M1.4/M2.4/M3.4/M4.4/
M5.4, MT.3. **Geometry = 0** (136: 16 density; +1 DCF.1a).
First pass had V3.4a x3/MIMTM.1 x2/M1.2a x1 from shield ties/
Cc3/Cfb3 drops — fixed (column stubs, Cc3 y+1.2, drop x-0.1),
rerun clean above.
LVS deep 5LM/mim-B/mim_cap=2/11K/poly_res=3k/combine/
top_lvl_pins/check_ports vs corrected augmented:
`INFO : Congratulations! Netlists match.`
Extracted: Rz 50,006 ohm GCM-OUT, Cc 7.5pF GA-GCM, Cfb 8pF
OUT-FB, Cff 10pF, Cgpre 5pF exact.

## PEX re-extraction [E lumped method, M139]
Magic rev715 (tools/magic/bin; system magic segfaults on this
GDS) fresh on ldo140.gds, ext2spice lvs cthresh 0.1
(magic/run_ldo140.tcl). 808 caps 8.24pF; coupling 7.40pF,
lumped-to-vss 0.81pF, dropped anon-anon 0.03pF, unmapped 0
(pex_map140.py; mapping adds na2/nb2/nt/no -> xerr.*, which
139 left unmapped — method delta stated). No series R.
Coupling totals vs 139: fb->vdd/vpre/vsw 50.4->48.8fF (fb-vdd
33.9-><12fF shielded, but fb-vsw 5.4->31.6fF and fb-gpre
5.4->34.1fF from Cfb3 plate over MEGA field — honest trade,
net PSRR still passes with margin); fb->vss 75->99.8fF,
ga->vss 95->149.1fF (shields working); ga->supply
11.9->12.7fF. Signoff RC/fill/EM-IR still owed.

## Sim [M] (sim/run140.py, ngspice42, il5m, v3.3, PSRR 100Hz-10MHz)
Anchor (old Cc6/Rz100k/Cfb6, sch) reproduces Mission136 exact:
tt27 vout 2.492295V PSRRmin 35.78dB; ss105 2.492122/34.45;
ff-40 2.492797/43.42.
New sch (Cc7.5/Rz50k/Cfb8): tt27 38.00, ss-40 36.01,
ss105 36.07 dB; vout unchanged (DC-open caps, Rz no DC path).
PEX140 as-drawn:
| corner | vout V | Iq uA | PSRRmin dB | @Hz | PSRR@819k | 139 PSRR |
|---|---|---|---|---|---|---|
| tt-40 | 2.492275 | 532.8 | **32.17 PASS** | 891k | 32.30 | 27.94 FAIL |
| tt27 | 2.492295 | 532.3 | **33.41 PASS** | 708k | 33.60 | 30.26 |
| tt105 | 2.492367 | 531.9 | **35.11 PASS** | 562k | 36.40 | 33.39 |
| ss-40 | 2.492184 | 527.2 | **31.07 PASS** | 794k | 31.07 | 27.00 FAIL |
| ss27 | 2.492150 | 526.4 | **31.39 PASS** | 631k | 31.95 | 28.17 FAIL |
| ss105 | 2.492122 | 525.9 | **31.60 PASS** | 501k | 33.57 | 29.27 FAIL |
| ff-40 | 2.492797 | 535.7 | **40.14 PASS** | 1.00M | 40.35 | 38.47 |
| ff27 | 2.492797 | 537.2 | **39.86 PASS** | 708k | 39.92 | 39.61 |
| ff105 | 2.492798 | 543.4 | **39.40 PASS** | 562k | 40.29 | 40.15 |
OP no latch 9/9 (gpre ~0, na_att 1.327-1.342V vs na_ota
1.026-1.770V — separate nodes, tt27 1.335 vs 1.383V as 139
diagnosed). Iq/vout identical to 139 intent (compensation
only). Peaking: vm(out) max negative all corners/loads [M].
Startup as-drawn PEX140, vdd/vref ramp 10us:
tt27 il0.1m final 2.493088V pk 56.17mA settle10mV 60.1us;
tt27 il5m 2.492295V/56.17mA/69.9us (rerun tran200n after
contention timeout); ss105 il0.1m 2.494559/44.36mA/65.9us,
il5m 2.492122/44.36/73.3us; ff-40 il0.1m 2.492803/63.85mA/
51.7us, il5m 2.492797/63.88/62.9us (method=gear reltol1e-3 —
default trap timed out 900s at ff-40, solver artifact class
as 139 r1u timeouts; OP + gear tran both show no latch).
Inrush 56-64mA class unchanged — board limit still owed.

## PPA
Area **123,772 um2** (327.7x377.7) vs 121,657 (322.1x377.7):
**+2,115 um2 (+1.74%)**, all spine widening 21->28 tracks
(caps fit existing empties/over-field, Rz shorter). Iq
532uA tt27 unchanged. Drawn analog sum [E]: 1,502,446+2,115
= 1,504,561 um2 before BG-slice delta; envelope refit owed
at assembly (spine +5.6um width).

## Retained / limits
Density fill die-level (17 items); signoff RC (lumped C only),
EM/IR, assembly routing/pin map; channel-bus shielding not
done; Cfb3-over-MEGA fb-vsw/gpre coupling (above); Cc3 over
COMP devices coupling in PEX; Rz50k requal: Cout/load loop PM
sweep, brownout/backfeed, noise, mismatch MC not rerun
(139 values for old comp: noise 49.1uVrms, MC sigma 1.90mV —
do not carry over silently); 3k matching scenario-only;
inrush board limit; AFE-rail/pad freeze (M135 gate);
same-name audit other blocks; craft accept pending owner
drawing review. Production HOLD, no push, AFE not closed,
0 fully qualified. Staged local only.

## Files / rerun
gen140_ldo.py, ldo140.gds, ldo140_augmented.spice,
info140_ldo.json, draw140_ldo.py, ldo140_nofill.png/.svg,
run_verify140_ldo.sh, drc/lvs logs+db, extracted140_ldo.cir,
audit_netnames140.py, magic/run_ldo140.tcl + extraction,
pex_map140.py, pex_ldo140.spice, pex_stats140.json,
sim/ldo140.spice, sim/run140.py, sim/results140.json,
sim/results140_startup_r2.json, sim/sweep139pex*.json,
decks/, logs/, raw/, probe140.py.
Rerun: klayout-venv python gen140_ldo.py; ./run_verify140_ldo.sh;
python3 audit_netnames140.py; magic extraction (tcl);
python3 pex_map140.py; python3 sim/run140.py; python3 probe140.py
