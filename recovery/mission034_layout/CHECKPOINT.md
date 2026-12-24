# Mission034 loop B layout — OTA clean029 interconnect + fill + LVS + PEX
KLayout 0.30.14 (~/workspace/tools/klayout030), GF180MCU foundry DRC/LVS decks
(variant gf180mcuD / LVS 5LM 11K), Magic 8.3.715 (~/workspace/tools/magic).
Base: mission033 arrays. No push/ZIP (parent packages). Production HOLD unchanged.

## What was built (gen034.py, integer-nm, 5nm-grid asserted)
All 6 arrays interconnected into OTA core nets (input pair, fold, n-cascode,
p-mirror, p-cascode, tail): M1 straps -> via1 (exact 260nm) -> M2 stubs ->
via2 -> M3 row buses in channel above gate pads -> via3 -> M4 trunks
(x~308-334, vdd/vss 1.8um wide, others 0.6) with uppercase net labels (46,10).
Finger assignment: end fingers = dummies (S/D/G tied to well/supply), ABBA
interleave except PCASC regrouped A-half/B-half with split nwell+tap so
bulk(mpc1)=nb, bulk(mpc2)=no per clean029 (033 single nwell cannot; matching
tradeoff for p-cascode noted). Tap straps tied: INP ntap=nt, PMIR/TAIL=vdd,
PCASC=nb/no, FOLD/NCASC ptap=vss. Bbox 340x142.7um, area 48,518um2.
Chopper switches/clamps not in clean029 core, not laid out: G1/G2, ND1A/ND2A,
ND1B/ND2B, ND1C/ND2C brought to labelled trunks as pins (18 pins total).

## Key finding: device flavour
033 arrays carry dualgate (55,0) => LVS extracts pfet/nfet_06v0 (MV), but
clean029 schematic is pfet/nfet_03v3. LV variant (no dualgate) extracts
03v3 and passes same DRC. Final = *_lv GDS. MV GDS kept as iteration evidence.

## Results per check (separate verdicts)
- Interconnect geometry DRC (ota034_core_lv.gds): PASS except density —
  10 violations, all die-level density (DCF.1a 2, DCF.1b, PL.8, M1.4-M5.4,
  MT.3 x1 ea), zero geometry/via/antenna/contact violations. Coverage:
  COMP 18.7% (req>=25), poly 12.5% (>=14), M1 4.5/M2 2.5/M3 9.3/M4 2.3/M5 0/
  MT 0% (>30 ea). Log drc_core_lv.log.
- Dummy fill + density DRC (ota034_fill_lv.gds): PASS — DRC SUCCESS,
  0 violations full foundry deck. Fill on datatype-4 dummy layers with deck
  keepouts (DM.3 >=2um to circuit metal, DCF.4 >=3.5, DPF.5 >=5, DPF.1 poly
  dummy covering comp dummy 6x6-over-4x4): COMP 32.4%, poly 16.7%,
  M1 33.4/M2 37.7/M3 35.1/M4 38.0/M5 37.7/MT 37.7%. Block-level test only:
  uniformity/window density, fill cap impact, and die-level integration
  NOT qualified. Log drc_fill_lv.log.
- LVS vs augmented as-laid netlist (clean029 + 12 dummy fingers + NCASC
  bulk=vss): PASS — "Netlists match", 17/17 device groups, all nets/pins,
  on both core_lv and fill_lv (fill does not break LVS). lvs_lv_augmented.log,
  lvs_fill_lv_augmented.log, extracted_lv_augmented.cir.
- LVS vs clean029 netlist as-is: FAIL, exactly 2 discrepancy classes, no
  others: (1) 12 dummy fingers (6 groups) absent from schematic;
  (2) NCASC bulk: schematic nd1c/nd2c vs layout substrate vss (plain NMOS
  cannot bulk-to-source; needs DNWELL triple-well variant or schematic
  bulk change + re-sim — owner/design decision, not done here).
  9/11 core devices match. lvs_lv_clean029.log, lvs_parse.txt.
- PEX capacitance: DONE two ways, cross-checked ~15%.
  (a) Magic extraction (magic_pex/ota034_magic_pex.spice): 138 fingers
  (104 pfet + 34 nfet), 1024 caps, 1145fF total; top-level interconnect
  node caps: NA 122, NB 110, NT 102, OUT 82, ND1A 70, G1 67, G2 68,
  PB_FOLD 64, NO 63, ND1B 61, ND2B 61, ND1C/ND2C 56, ND2A 52,
  NB_CASCN 49, PB_TAIL 39, VDD 71, VSS 219 fF (per-net sum, coupling
  counted on both nets).
  (b) Analytic estimate (pex_est.py/PEX_ESTIMATE.md, M2-M4 only, Magic
  extract-tech coefficients): NA 116, NT 109, NB 107, OUT 74, ND1A 63,
  G1 58 fF etc. Wire cap dominated by M3 bus extensions to east trunks;
  compaction/pin placement can cut single-row nets (ND*/G*) substantially.
  Junction/gate cap in device AS/AD/PS/PD, not in wire numbers. No RC
  (resistance) extraction, no post-layout sim run this loop.

## Limits / next
Not full OTA (no chop switches/clamps/bias/trim), no EM/IR (0.6um trunks
are connectivity-proof, not current-qualified), PCASC matching degraded by
grouping, NCASC bulk decision open, fill is block-level density proof only,
row pitch 24um uncompacted, no antenna issue found by deck but gate nets
carry ~60fF wire. Next: NCASC bulk decision (DNWELL vs schem change),
chop switch layout + connect ND*/G* pins, compact floorplan/trunk placement,
post-layout sim with Magic PEX netlist.
SHA256: gen034.py f3790fd1…; ota034_core_lv.gds 60f1597a…;
ota034_fill_lv.gds c28a85f6…; magic PEX spice 837ebfd0….
