# Mission063 Batch3/4 — remaining analog + physical — CONDITIONAL / production HOLD / local only, NO PUSH

2026-12-25. Evidence synthesis from Missions 048–062 checkpoints (paths in
matrix) + bounded checks run here: (1) DRC lyrdb category recount for 058
(verified: fill-clean driver/PGA/ref/LDO = 0; aux_fill 13 = DCF.1b + DF.14/16_LV
x6 each; int_fill 2 density — matches 058 checkpoint); (2) LVS log grep 055
("Netlists match" ota/comp/bias/bg; netgen comp unique, AS/AD/PS/PD property
errors only); (3) passive compaction + AFE fit calculation
`passive_compaction063.py/.json` from 062 geometry. No new transistor sims:
existing PVT/MC evidence is the record; rerunning identical decks adds nothing.
Gates provisional engineering gates, ≤105 °C, none relaxed. **No block is
physically signoff-qualified. Every row NOT_QUALIFIED or BLOCKED** — see
`PHYSICAL_SIGNOFF_MATRIX_063.csv` (13 rows).

## Comparator (t2x2) — schematic strongest, physical NOT_QUALIFIED
048: PVT 81/81 correct, offset σ0.86 mV tt27 (provisional ≤2), energy ~33 pJ.
050 t2x2 + bandgap-fed tails: worst delay 146 ns ss−40 @1 mV vs 400 ns budget
(2.7× margin), 9/9 in 056 chain deck. Retained: CM kickback ~19 mV into
floating 2 pF (differential residual −0.3 mV pass) — system risk if Int2 node
floats / CM headroom; kickback into real Int2 node never run. Layout 055
10,329 µm² sparse, foundry DRC fill 0, LVS PASS vs augmented (T2/NB/NA bulk=vss,
DNWELL isolation not drawn — bulk decision owed). Cap-PEX delay number is a
known artefact (055, invalid for latch nodes); RC/coupling PEX NOT_RUN, so
post-layout delay is unproven despite schematic margin.

## LDO / POR / bias / ref driver
- **LDO** (2.5 V, assumed 0.1–5 mA — owner spec pending, BLOCKED on spec):
  054 ringing fixed (Cc5/Cfb1/Rz5k/Cout33 nF ext+ESR0.5/pass200/buf8, settle
  1.7–2.6 µs, PSRR@819k 16.4–20.3 dB, dropout regulates 2.6 V/5 mA). Retained
  FAIL: PSRR min 7–9 dB, idd 213 µA, step-down tail, ff−40/ss−40 + exact
  dropout not run, external Cout assumption. Layout 058 MOS 48,654 µm² fill
  DRC 0 / LVS augmented PASS; divider 1.05M/1M + Cc5p/Cfb1p/Cff10p not in MOS
  layout (divider in 062 resbank). RC PEX / PVT post-layout NOT_RUN.
- **POR/bias_valid: BLOCKED, owner-reserved (POR42).** 061 diode-floor fix
  removes slow-ramp overshoot (peak ≤1.252 V all corners/ramps, brownout
  recovery clean) but reference is still invalid during ramp/dip; blanking
  ≥~300 µs [E, 056 ss−40 settle] + bias_valid gating mandatory, no conversion/
  relay before it. No POR circuit drawn or qualified; FW/RTL bias_valid absent
  (SM-RECOVERY-008). Owner fills + execution approval still owed.
- **Bias049**: schematic PASS bandgap-fed (Itail 72.0–73.4 µA PVT, MC σ1.3%;
  resistor-fed variant REJECTED, follower Vos +814 mV ff). Layout 055
  4,039 µm² fill-clean/LVS-augmented; Rnb90k + Cnb10p not integrated in layout;
  master absolute accuracy = bandgap trim, unproven end-to-end.
- **Ref driver**: two candidates, architecture not frozen. Hybrid k0.25
  (054: err381 −0.88..+0.16 mV PVT, MC σ0.46 mV; peak 70 mV / periodic-ff
  175 mV retained) vs refgen059 BG-derived buffers (Vcm 1.641–1.660 V over
  PVT, supply sens ~3 µV — fixes 056 VDD/2 FAIL; but 0.66–0.76 mA for 3
  full-size buffers, packet ripple 32–41 mVpp FAIL; 060 split-packet×4 +
  Kelvin clean node 1.23–1.62 mVpp, dirty 9.4–9.8 mVpp, no spec exists).
  Layout 058 ref hybrid 21,835 µm² (k0.5 scaling assumed) fill-clean;
  refgen059 buffers not laid out; decap (Cdec20p+Cc5–10p/buffer MIM
  ≈15–30k µm²) strains keepout — MOS/shared decap owed. vref node is
  gate-load only (059 measured collapse) — layout must respect it.

## Passive compaction (063 calc from 062 geometry, [E] labelled)
MIM-B 2 fF/µm², 1 pF unit FuseTop 25×20=500 µm², drawn pitch 31×30;
compact pitch 28.5×27=769.5 µm²/unit (062 proposal). Resistor W2 compact
[E] 125 µm²/10k-unit, 509 µm²/50k LDO-div unit.
| bank | drawn sparse | compact [E] | FuseTop floor |
|---|---:|---:|---:|
| intcaps 11u/9.5pF | 36,340 | 8,464 | 4,750 |
| pgacaps 75u/75pF (incl Cnb10) | 118,015 | 57,712 | 37,500 |
| resbank 71u | 50,832 | 24,619 | — |
Compaction saves ~114k µm² total [E] but is **not drawn**: common-centroid/
dummies for Cs/Cd/Cf ratio, shared bottom plates (≤10k µm² FuseTop,
MIMTM.11), fill DRC, bottom-plate parasitic, terminal-R shift (~+2%/unit [E])
all NOT_QUALIFIED. Cfb47p alone = 23,500 µm² FuseTop hard floor.

## DRC / LVS / PEX status (all blocks)
Foundry DRC (KLayout gf180mcuD deep): geometry/via/contact/well clean
everywhere drawn; violations are die-density only, cured by fill except
OTA-core M1.4 (055), aux DF.14/16 dummy-fill ×12 + DCF.1b (058, recounted
here), int_fill density ×2, passive banks density-only (062). LVS PASS
everywhere drawn **vs as-laid augmented schematic only** (dummies incl.,
bulk as laid ≠ schematic bulk: OTA/comp/BG NCASC etc.) — interconnect proof,
not manufacturability of the simulated schematic. PEX: Magic cap-only
(055: OTA 734/comp 410/bias 153/BG 2,001 fF) + OTA RC extraction unblocked
062 (632R/267C, validated vs analytic line R; well-R skipped). RC PEX for
comp/PGA/driver/aux/ref/LDO/BG NOT_RUN; post-layout PVT only OTA follower
(ss105 UGB 7.84 MHz <8 FAIL retained, cap-only 8.60 superseded). EM/IR,
guard rings beyond tap rails, window/CMP density: NOT_RUN. BG physical is
the weakest: MOS-only generator GDS, R/PNP/MIM not drawn, foundry DRC/LVS
NOT_RUN (057/061 electrical fixes not in any layout).

## AFE fit vs 0.33 mm² and restated 18.7k µm²/OTA — FAIL as drawn, NOT proven compact
Per-OTA: core drawn 17,915 vs 18,700 keepout = +785 margin **core only**;
core+aux drawn 104,002 (+Cnb10p compact [E] 111,697) — aux/chop/trim do not
fit the per-OTA keepout as drawn (sparse trunk-street geometry; true compact
aux area unproven, not impossible).
AFE ledger (063 calc; MOS drawn sparse 055/058 + passives; shared =
bias/ref/LDO/BG-compact-footprint[E] 22,398; resbank counted once; missing
passives — LPF cap, bucket 20p, Vcm decap, BG Cvref, LDO caps — so totals
are lower bounds):
| | drawn sparse | MOS drawn + passive-compact [E] | vs 330k |
|---|---:|---:|---:|
| 1 ch | 619,955 | 505,563 | +175,563 over [E] |
| 3 ch | 1,564,349 | 1,273,599 | +943,599 over [E] |
Even crediting MOS compaction to OTA-core-like 163 µm²/finger [E]
(1,094 fingers/ch → ~178k/ch vs 317,842 drawn), 1 ch ≈366k [E] still exceeds
330k and 3 ch exceeds it ~3×. Conclusion, honest: **the 0.33 mm² south
keepout cannot hold the current PGA×8 + driver×2 + aux-per-channel
architecture at 3 channels**; fit requires owner-level architecture/keepout
decision (share PGA/driver, drop aux per ch, larger AFE strip / die
repartition) — not a compaction pass. BG seed-R/Cpg/Cvref blow-up of 055/056
is retired by bgcompact/bg061 footprint [E], which is why this is now an
architecture-area problem, not a bandgap problem.

## Retained FAIL / BLOCKED summary
FAIL: AFE fit (above); OTA ss105 post-RC UGB; LDO PSRR-min; Vcm packet
ripple (dirty node); driver output ripple/flicker referral; Int2 ff drift;
PGA dynamic gain/ripple; comp CM kickback system risk; flicker fnoicor=1 +
20 mV (062, unchanged). BLOCKED: POR42 (owner), LDO load spec (owner),
ref architecture freeze, bulk decisions, BG layout, RC PEX for 6 blocks,
foundry/fnoicor. Production HOLD. Nothing pushed.
Next in order: (1) owner AFE architecture/keepout decision; (2) BG061 real
layout + foundry DRC/LVS; (3) RC-extract comp/PGA/driver with 062 recipe;
(4) passive compact redraw + fill; (5) POR42 fills.
Files: PHYSICAL_SIGNOFF_MATRIX_063.csv, passive_compaction063.py/.json,
this checkpoint, MANIFEST.sha256.
