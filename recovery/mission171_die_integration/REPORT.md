# Mission171 — Die integration + PDN/density audit

Date: 2027-01-01. Owner: "Die integration + PDN/density audit".
Candidate/audit only — production HOLD, 0 fully qualified, staged
local, not pushed. No BG change. [M] measured, [E] estimate,
[U] unmeasured/owed.

## Plain verdict

**The die does not integrate as-is. The merged GDS exists and is
geometrically complete, but it contains real collisions: 810 digital
signal nets route M4/M5 over the analog strip (only placement/M2/M3
were blocked there), overlapping analog metal by M4 19,380 µm² and
M5 30,997 µm² [M] — shorts, not a signoff candidate.** Clearing them
means digital reroute with M4/M5 blockage over analog, which
invalidates Mission157 DRT0/antenna0/RCX-STA (ss hold +32 ps thin)
until DRT+antenna+RCX re-close. Separately: no analog control
interface exists in the digital netlist, AVDD/AVSS are single-pad
stubs, and die density without outside-analog fill is short on
COMP/M2 (window rules worse). This mission's value is the quantified
blocker list + sized PDN design + merge machinery, not closure.

## 1. Merge (merge171.py → chip171_merged.gds, 180 MB local)

- Digital157 DEF streamed manually (OpenROAD has no write_gds;
  DEF re-parse also rejects its own SOFT+PARTIAL blockage): 61,392
  components instantiated from PDK stdcell/SRAM/IO GDS (0 missing),
  375,964 via points, 66,057 RECT patches, routed wires M1–M5,
  87 pin shapes [M]. Parser validation (child A): wirelength
  5,505,450 vs reported 5,505,469 µm; vias 343,003 vs 343,031 [M].
- Analog170F placed at (380,380) µm; dummy datatype-4 **clipped to
  obstruction** local x≤2346, y∈[0,810] — unclipped fill spills
  east/north into digital (DCOMP east 27.2k µm² etc.) [M]. Circuit
  stubs kept: bbox die [380,364.4]–[2828.5,1225.2] vs obstruction
  [380,380]–[2726.1,1190] [M].
- Merged bbox [26,26]–[3274,3274] µm (pad ring; SW corner cell
  missing in DEF, ring continuity unproven [M]).
- Wire end caps square / via enclosures from VIARULE [E approx] —
  merge is audit geometry, not a stream-out replacement.

## 2. Collision audit [M]

Digital wire metal inside analog strip: M3 33,127 / M4 143,518 /
M5 229,371 µm²; overlap with analog circuit metal: M3 326 /
**M4 19,380 / M5 30,997 µm²**. 810 nets, 764,410 µm over strip
(M4 356,232 + M5 408,178 + M3 213) [M, child A]. Root cause:
floorplan blockages covered placement+M2+M3 only. Also 4,562
digital cells in soft-partial 0.7 notches at strip north edge
(overlap vs analog north stubs to check), eFuse keepout crossed by
14.3k µm M4/M5 [M]. **DRC/LVS on merged GDS not run** — known
shorts make it meaningless until reroute; analog-only DRC45/LVS
match (Mission170) and digital DRT0/antenna0/STA (Mission157)
remain valid only for their separate geometries. Antenna/STA
preservation: merge itself changes no digital netlist, but any
collision-clearing reroute or interface reconnect voids them.

## 3. Interface nets [M, children A+B]

- Analog 136 ports: 3 supply + 6 sense to pads, 91 digital-interface
  (56 BG trim + 25 BG ctrl/clock + 10 data/control), 26 internal-only
  (do not connect; VREF/VCM stubs terminate with keepout),
  10 missing source (CLK_V16 1.6 V, POR_NT1, 8 BG ib/ic feeds).
- Digital side: **none of it exists** — adc_phi/comp_clk/latch_en
  drive east test pads, comp bits come from east input pads, sense
  ASIG pads unrouted internally, PGA gain/BG trim/POR/bias_valid/
  VREF/VCM/VREG25 absent. Interface is a netlist+RTL slice, then
  reroute+re-STA, not a wire-up.
- Sense pairs not pad-aligned (Δx −256…+17 µm), p/n undocumented;
  BG south fence (48 lines) must escape south→east channel.
- VREG25 cannot be powered as drawn: LDO150 vsw/vpre internal-only,
  ldo_vin/ldo_cpre pads connect to nothing [M]. ECO or drop option
  (owner call); depopulated default unaffected. Unpowered-LDO
  leakage sim still owed [U].

## 4. PDN [M geometry, E electrical — child B design]

- As drawn: AVDD/AVSS single-pad stubs (9.5/10.25 µm fingers
  M2–M5, y368–450, no distribution); analog 1 µm trunks, pad-fed
  loop IR ~65 mV [E], J ~0.9–1.78 mA/µm over assumed class.
  VDD/VSS PDN is obstruction-aware and stays out of analog [M].
- Sized fix (not drawn): south pair M4 8 µm + M5 5 µm in stub
  fence, east riser M5+M4 12 µm in x2346–2540 channel, north pair
  8 µm in y810–850 channel, ≥5 taps/rail → loop IR ~3 mV [E],
  J ≤0.26 mA/µm. 1×avdd+2×avss enough at 1.78 mA [E]; extra
  avdd2 slot or ldo_vin repurpose is owner call (89-pad/VREG
  trade). ESD clamp, foundry sheet-R/EM, extracted IR, decap,
  supply-noise sim owed [U]. Do not feed AVDD from VDD pads.

## 5. Die density [M, merged GDS incl. clipped analog dummy,
no fill outside analog]

Die coverage: COMP 29.44 / POLY 15.23 / M1 30.77 / **M2 25.53** /
M3 34.27 / M4 40.08 / M5 31.44% vs deck COMP≥25, POLY≥14,
metal>30. Core-only: COMP 28.28, M2 20.24, M5 19.29%.
Global averages hide window failures (analog DCF.1a 39 already);
M2 and local windows need aggressive fill outside analog/clock,
respecting Mission156 ECO keepout + clock/VREF keepouts, after
reroute/strap routing. Fill before reroute would be wasted.

## Honest blockers / next steps (dependency order)

1. **Digital reroute slice**: M4/M5 (+M3) blockage over analog
   bbox, interface netlist (COMP bits, CLK_EN/M, POR/BO, BG
   trim/ctrl shadow regs, sense pad hookup), then DRT+antenna+
   RCX-STA re-close. Biggest slice; ss hold margin thin.
2. PDN strap ring draw + sense/BG-fence escape route + coupling.
3. Missing sources: CLK_V16 generator, POR_NT1, BG ib/ic
   termination, VDAC/VCM drive proof (assumed mapping).
4. VREG25 ECO-or-drop owner call; unpowered-LDO sim.
5. Die fill + window density, then full DRC/LVS/EM/IR/PEX.
6. SW corner cell + IO ring continuity; eFuse macro/keepout.

## Deliverables

- fullchip171.png (also ~/workspace/fullchip171.png)
- chip171_merged.gds 180 MB local only (excluded from ZIP, regen
  via merge171.py), merge171.json/log
- digital_audit.md/json + audit_digital157.py (child A)
- analog_interface.md/json (child B, 136-port appendix)
- audit171.py/json, render171.py, probe171.py
