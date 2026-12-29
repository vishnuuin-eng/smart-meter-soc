# Mission134A BG x2 + LDO layout area compaction
2026-12-29 GF180MCU (variant D 5LM MIM-B), production HOLD, NO push,
staged local. Layout-only: no device size / schematic change in either
block. AFE not closed, 0 fully qualified.
Drawing (no fills): bg_ldo134_nofill.png, also
~/workspace/bg_ldo134_nofill.png; per-block bg134_x2_nofill.png/.svg,
ldo134_nofill.png/.svg.

## Result [M]
| block | before | after | delta |
|---|---|---|---|
| BG x2 (M121->134) | 1025.9x813.0um = 834,046um2, fill 75.8% | **1004.9x796.5um = 800,392um2, fill 79.0%** | **-33,654um2 (-4.0%)** |
| LDO (M131->134) | 568.6x506.9um = 288,223um2 | **556.1x448.4um = 249,355um2** | **-38,868um2 (-13.5%)** |
| combined | 1,122,269um2 | 1,049,747um2 | **-72,522um2 (-6.5%)** |

## LDO changes (gen134_ldo.py, from gen131.py) [M]
Same devices/sizes/fingering/augmented netlist topology as M131
(cell renamed LDO134). Compaction levers, in impact order:
1. **Resistor serpentine pitch 3.2 -> 2.3um** (W1 ppolyf_u,
   pitch_y=W+1.3). Not a new geometry: DAC121 Rref ppolyf_u already
   drawn DRC-clean at pitch 2.3 with identical PPLUS/SAB/RESMK
   primitive. Segment L/W/counts unchanged, values unchanged.
   RES band 158.9->114.5um, RES3 mega 278.9->201.1um,
   RES2A 96.5->70.7um tall.
2. Unused channel track reserve removed (RES nt14->8 = tracks_used,
   RES3 12->7, RES2B 11->10, RES2A 8->5) and PASS..COMP channel
   pad 2.9->2.6um. (Pad 1.6 was tried and rejected: VIA2 landings
   short onto next strip tap M1, body|gpre|vss LVS short [M].)
3. MOS east column + caps + spine shifted west 10um (XO 322->312,
   SPINE_L 545->535), guard east margin trimmed: width -12.5um.
4. Cap slot fill: Cfb2 moved into empty BUF-row slot (468,148),
   Cgpre0/1/2 stacked beside RES2A (480,374/400/426); plate sizes/
   values unchanged, bottom plate still to driven net (out/vsw).
   West stack shifted +3um and RES2B channel raised so west/east
   M3 bus channels no longer overlap (three M3-short iterations
   root-caused and fixed [M]).

## BG changes (gen134_bg.py, from gen121.py) [M]
Blocks byte-identical instances (CORE115/AUX121/DAC121/NOTCH121),
same placement topology/mirroring, 94 top ports. Integration only:
- Margins MX 8->5, MBOT 12->9, MTOP 16->13; block GAP 12->7;
  channels CH1 16->10.5, CH2 20->15.0um.
- M3 channel tracks pitch 1.05->0.75 (ch2, w0.44) / 0.72 (top,
  w0.40); power trunks M4 width 2.5->2.0um, centres tightened;
  power verticals 1.8->1.0um side / 1.2um centre, shared centre
  guard strip narrowed to 0.8um.
- Cores shifted outward 2.5um from group centre to restore the
  M121 escape-to-AUX-cap-terminal alignment (centred cores put the
  icn2 M3 escape on the AUX cap terminal column: icn2A|icn2B|vdd
  LVS short [M], fixed by the shift, no jog needed).
- AUX-escape M3 transitions and antenna-diode/ptap placement
  parameterised relative to placement (were absolute x/y in M121),
  so the generator is now genuinely re-floorplannable.

## DRC / LVS [M] verbatim
Foundry DRC variant D, LVS deep 5LM/mim-B/mim_cap=2/11K/poly_res=3k/
combine/top_lvl_pins/check_ports (same decks/options as M121/M131):
- BG134_X2: `DRC RESULT: FAILURE (54 violation(s))` — all density:
  DCF.1a x46, DCF.1b, PL.8, MT.3, M1.4/M2.4/M3.4/M4.4/M5.4.
  **Geometry = 0** (M121: 61 density, geometry 0).
  LVS: `INFO : Congratulations! Netlists match.`
- LDO134: `DRC RESULT: FAILURE (16 violation(s))` — all density:
  DCF.1a x9, DCF.1b, MT.3, M1.4/M2.4/M3.4/M4.4/M5.4 (PL.8 gone).
  **Geometry = 0** (M131: 18 density, geometry 0).
  LVS: `INFO : Congratulations! Netlists match.`
Self-check routing violations BG = 0 [M].
Rerun: klayout-venv python gen134_bg.py; ./run_verify134_bg.sh;
python gen134_ldo.py; ./run_verify134_ldo.sh;
python draw134_bg.py; python draw134_ldo.py; python draw134_combined.py

## Electrical impact
- No schematic/device change either block, so M121 BG PEX anchor
  (vout 1.216399V, ripple 98.2uVpp, Idd 257.4uA tt27) and M131 LDO
  PEX-est PSRR (35.43/34.04/42.14dB) remain the circuit evidence.
- [E] BG inter-block net lengths shrink ~2-4% (channels/margins);
  power trunk width 2.5->2.0um raises trunk resistance ~25% per
  unit length, partly offset by shorter runs — EM/IR still owed,
  re-check before any PPA claim. LDO resistor pitch 2.3 raises
  resistor-to-resistor coupling/thermal gradient vs 3.2 (same pitch
  as DAC Rref); divider/attenuator matching MC post-layout owed.
- NOT measured: PEX re-extraction, post-layout MC/noise either
  block. No new sim claim made here.

## Retained limits
Density fill die-level (54 BG + 16 LDO density items); BG bulk=vss
as-laid vs DNWELL decision; EM/IR; trim register/clockgen not
drawn; ff-40 nb overshoot POR42 flag; LDO inrush 58.9mA board
limit, brownout/latch MC post-layout, bulk body/gp dynamic wells.
Production HOLD, no push.

## Quantified next levers [E] (not done, owner/slice call)
- BG block-internal: block sum 632,125um2 is now 79% of bbox;
  integration squeeze is near its floor (~-1% more [E]). Real gain
  needs block redraw: CORE spine 26 tracks + band channels,
  CONST/ATT_SW band, NOTCH cap/MOS zones. A mirror-symmetric
  repack search (random bottom-left, gap8) found 913x766um inner
  packing [E] vs current ~1005x797, but it breaks A/B symmetry,
  pin adjacency and escape-over-cap rules — not usable as-is;
  a symmetry-constrained repack is the honest next study.
- LDO: resistor field is still dominant (total drawn L ~31.6mm W1;
  field ~72.7k um2 at pitch2.3 before tap/NWELL overhead [E]).
  Layout-only remainder: split RES2A into a bottom strip
  (~-12um height, -6.7k um2 [E], cap-slot routing to solve),
  spine track sharing 21 tracks. Beyond that needs schematic
  change — **candidate needing requal, NOT done**: MOS
  pseudo-resistor / ppolyf_u_3k for mega Rgpd/Rcpu (3.3Mohm each)
  would remove most of RES3 (201um tall west band) but changes
  TC/leakage/startup behaviour; owner decision + full requal.
