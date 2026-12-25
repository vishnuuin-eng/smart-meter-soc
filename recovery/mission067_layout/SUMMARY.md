# Mission067 slice C — drawn layout mux+CGA+OTA, DRC/LVS/RC-PEX

2026-12-25. Local only, production HOLD, no push/ZIP. GF180MCU variant D, 5LM,
MIM-B 2 fF/µm². Tools: KLayout 0.30.14 (restored, stub libpulse-mainloop-glib,
`scripts/klayout067.sh`), Magic 8.3.715, ngspice-42, foundry DRC/LVS decks deep mode.

## Drawn (scripts/gen067.py)
- **Mux+CGA switches**: 11 main TG (mux V/I/N → vin, az_in, amp_in, az_unity, cms,
  gain8, dump, pq, smp; 066 topology/clocks incl. reversed dump) Wn16/Wp32 L0.5
  as unit fingers W8 (n=2, p=4) + 8 half-size dummy TG (Wn8/Wp16, opposite phase,
  sensitive node) on CGA switches + end dummies. Mux TG = tg_big size is an
  **assumption** (066 sized CGA switches only). Rows SW_N/SW_P1/SW_P2, M2 stubs/
  M3 buses/M4 east trunks (055 method). Block **150.2×115.2 µm = 17,303 µm²**
  (incl. 29-net trunk street) vs 066 shelf allowances mux+AA 2,433 + CMS 3,000 +
  integrator switches 8,000 = 13,433 µm² — **drawn switches exceed allowance by
  ~29%**; trunk street + clock nets dominate, compaction owed.
- **CGA caps**: Cin1 2 p + Cin2 14 p + Cf 2 p = 18×1 pF MIM units (062 geometry,
  pitch 29×32 µm compacted from 31×30 sparse), 2 rows, M5 top/M3 bottom buses,
  pin straps cinL/cinBr/inn/out. Block **260.5×77 µm = 20,059 µm²** for 18 pF
  (FuseTop floor 9,000). No common-centroid/dummy caps — ratio matching NOT verified.
- **OTA core**: ota055.gds flattened shapes offset to x558–687, y31–171
  (128.7×139.2 µm = 17,915 µm², I_merge_GH, NCASC bulk=vss as laid, g1=vcm, g2=inn).
  **Height 139 µm > 066 shelf height 92 µm** — two-shelf floorplan is incompatible
  with drawn OTA aspect; this layout uses full 200 µm height for the chain.
- **Interconnect**: M5 north tracks cinL/out/vcm/vdd, south tracks vss/inn/cinBr,
  M4 drops. **OTA split-net defect fixed in layout**: nd1a/nd1b/nd1c and
  nd2a/nd2b/nd2c were unconnected in ota055 (062 linked them externally in sim);
  post-layout sim here first showed OTA saturated (out 2.26 V) — M5 straps added
  north (y196.2/198.2), schematic nets merged. Any reuse of ota055.gds alone
  inherits the defect.
- Drawn core bbox **678.7×191.1 µm** (x8–687, y7.5–198.6), west 42% of frame width.
  East x687–1650 is **reserved, other AFE blocks NOT drawn** (aux/comp/PQ/shared/
  state caps/integrator caps absent) — no full-AFE fit claim. Frame GDS adds dummy
  fill (whole-tile, keepouts incl. FuseTop 6 µm DM.8) over full 1650×200.

## DRC / LVS (separate labels)
- **Frame (1650×200 + fill): foundry DRC SUCCESS, 0 violations** (deep mode).
- **Core (no fill): 14 violations, all die-level density** (DCF.1a×6, DCF.1b, PL.8,
  M1.4–M5.4, MT.3) — zero geometry/via/well/MIM violations. Density closes only
  with fill/other blocks, as 055/062.
- **LVS core: "Netlists match"** vs as-laid augmented schematic (dummies incl.,
  bulk as laid, OTA split nets merged by straps). Extracted caps exact combined:
  Cin2 14.0 p, Cin1 2.0 p, Cf 2.0 p. LVS = interconnect proof only, not
  manufacturability of as-simulated schematic (bulk discrepancies retained).
- Fixes during slice (evidence in logs): M2 stub spacing 0.25 µm (192× M2.2a,
  L0.5 gate stub), via enclosure at track ends (V4.3b/V3.3b), missing via4 at cap
  pins (LVS series-combined caps 1.75 p), DM*.8 dummy-to-FuseTop 6 µm (1,220 frame
  violations before keepout), fill tile fragments (whole-tile filter).

## Density (density067.json, incl. dummy layers)
Frame global: COMP 26.0%, POLY 53.6%, M1 63.8%, M2 57.5%, M3 61.2%, M4 40.1%,
M5 38.0%, MT 38.7%. Per 165×200 µm column: COMP 25.2–30.8% (≤70% GF180 max OK),
POLY 40.4–57.2%, M1 46.8–72.3% (east fill columns highest), M3 47.7–68.8%.
Core alone: COMP 6.1%, POLY 2.8% — fill/other blocks mandatory. East reserved
fill density is placeholder, not evidence other blocks fit.

## RC PEX (Magic, 062 recipe, scripts/magic_rc067.py)
Flattened core, extresist force-all 270 nets, skip nwell/pwell (well RC NOT incl.).
Extracted: **224 X** (206 MOS fingers + 18 MIM cap_mim_2f0_m4m5), **1,048 R**
(median 24.7 Ω, max segment 16.1 kΩ), **1,100 C** (Σ3.11 pF parasitic, max 94 fF).
Cap-to-supply: CINL 83 fF, CINBR 74 fF, INN 59 fF, OUT 48 fF, VCM 39 fF.

## Post-layout spot sim (scripts/postlayout067.py, static amp phase)
Clocks static (az off, amp/g8/pq/selI on), vinI in, Cl 1 p, Cadc 2 p, bias049
schematic, 100 MΩ out→inn DC feedback (AZ sets DC in real slot — **not** a slot
simulation, injection/AZ/CMS not exercised). Schem = augmented, RC = extracted.
| corner | gain schem→RC | f3dB schem→RC | step err @295 ns schem→RC |
|---|---|---|---|
| tt27 | 7.996→7.882 (−1.4%) | 855→745 kHz (−13%) | +19.0→+23.9 mV |
| ss105 | 7.995→7.891 (−1.3%) | 648→591 kHz (−9%) | +26.8→+31.3 mV |
Step = +10 mV in, ideal −80 mV out; err vs ideal at 295 ns after step.
**Settling FAIL retained** (066 CGA bandwidth limit, τ~180 ns): RC parasitics
worsen f3dB/settling ~10–25%, layout is not the limiter, OTA UGB at β=1/9 is.
Gain error −1.4% post-layout (cap parasitics) needs cal/trim accounting.

## Retained FAIL / NOT_QUALIFIED
CGA slot settling/injection/CMS (066, unchanged); switch block +29% vs allowance;
OTA aspect vs two-shelf floorplan; cap ratio matching/common-centroid; NCASC
bulk=vss + switch bulk as laid (electrical rerun under as-laid bulk only via this
spot sim); well RC skipped; EM/IR (0.6 µm trunks connectivity-proof); guard rings
beyond tap rails; east blocks not drawn so frame DRC-0 is fill-assisted, not AFE
closure; flicker fnoicor=1, 20 mV, crosstalk alpha, POR42, sensor/referral
freezes unchanged. Production HOLD.

## Files
muxcgaota067_core.gds, muxcgaota067_frame.gds, muxcgaota067_schem_augmented.spice,
extracted067.cir, drc_{core,frame}.lyrdb, lvs_core.lvsdb, info067.json,
density067.json, rc_pex_results.json, postlayout_results.json, settle067.json,
layout067_core.svg, scripts/{gen067.py,klayout067.sh,run_verify067.sh,
magic_rc067.py,postlayout067.py,density067.py}, magic_rc/, decks/, logs/, raw/.
Next: (1) differential CGA redesign then redraw switches/caps; (2) switch trunk
compaction + clock routing plan; (3) cap common-centroid; (4) draw east blocks
(aux/comp/PQ/shared) or re-floorplan vs OTA aspect; (5) slot-accurate post-layout
tran with AZ/CMS sequencing.
