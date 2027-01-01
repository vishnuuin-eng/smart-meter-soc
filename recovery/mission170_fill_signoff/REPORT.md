# Mission170 — Fill regeneration + signoff audit (from Mission169 Rail A + CLK ECO)

Date: 2027-01-01. Owner: "Fill regeneration + signoff".
Candidate only — production HOLD, 0 blocks fully qualified,
staged local, not pushed. No BG change. [M] measured,
[E] estimate, [U] unmeasured.

## Plain verdict

**Cautious fill regenerated on the current assembly: DRC 117 →
45 (DCF.1a 39 + 6 die-global metal-density), geometry 0,
antenna 0, deep LVS netlists match on filled GDS, polygon
shorts 0, ports 136 = 136. Not DRC-clean: DCF.1a residual and
die-level metal density remain; EM/IR audit flags the 1 µm
supply trunks as an integration risk.**

## 1. Fill regeneration (fill170.py CAP_MK keepout 0 + fill170_pass3.py)

Mission167 cautious policy, regenerated on Mission169 GDS
(Rail A + CLK mirror generator), top cell ANALOG170F,
dummy datatype-4 only, no circuit geometry changed.
New vs 167: clock zone extended south to y310 and a hard
dummy keepout over the CLK bias generator
(x1039–1130, y310.3–332) [M].

- Tiles: DCOMP 19,884 + pass3 offset grid 2,361; DPOLY 3,515;
  DM1 11,493 / DM2 14,404 / DM3 18,790 / DM4 20,732 /
  DM5 17,628 [M].
- Coverage envelope: COMP 13.60 → **30.49%** (deck ≥25 PASS),
  POLY 9.49 → **15.50%** (≥14 PASS), M1 9.46 / M2 7.36 /
  M3 11.13 / M4 20.80 / M5 18.60% (deck >30, die-global) [M].
- Adjacent-layer dummy/circuit overlap **0 µm²** all metals [M].
- **DRC 45** = DCF.1a 39 + M1.4/M2.4/M3.4/M4.4/M5.4/MT.3 ×6;
  DCF.1b/PL.8 cleared, geometry 0, antenna 0, no
  dummy-spacing violations [M]. Same class counts as
  Mission167 fill — ECOs 168/169 cost no density.
- **Deep LVS: netlists match** on filled GDS [M];
  polygon check 0 multi-net / via-box [] [M].

DCF.1a 39 residual: voids >20 µm where cautious keepouts
exclude DCOMP (label keepouts, well rings, cap arrays,
east/north strip edges; first points in audit170.json).
Closing them needs relaxing own-policy keepouts or NDMY
patches — not done here; assembly COMP already 30.5%.

## 2. Dummy-coupling audit (audit170.py) [M geometry, U electrical]

- Dummy metal within 10 µm of clock labels: **0 µm²** all
  layers (keepout effective) [M].
- Adjacent-layer dummy overlap vs VREF/VCM routes: **0** [M].
- Dummy area within 2 µm of VREF route rects: DM1 434 /
  DM2 799 / DM3 793 / DM4 91 / DM5 46 µm²; VCM: 122 / 531 /
  812 / 60 / 6 µm² [M]. Mostly lower-metal tiles under the
  route — floating, series-coupled; no plate overlap.
- Electrical coupling **unmeasured**: extraction is blind to
  datatype-4 dummy, so no fill-coupling PEX claim. Signoff
  dummy-aware RC extraction still owed; mitigation is
  zero overlap + keepouts above.

## 3. EM/IR audit [E — sheet-R and currents estimated]

Total analog current ≈1.78 mA (AFE 1.45 + BG 0.257 +
CLK ~0.05 + BIAS/POR ~0.02) [E]. Supply trunks are 1.0 µm
wide: J ≈1.78 mA/µm if single-fed — likely over EM class
limits; single-end IR worst case AVDD south M3 segment
~100 Ω → ~177 mV, M5 segments ~30 Ω → ~53 mV [E].
Real feed is multi-pad/multi-point at die integration,
which divides current, but **trunk widening / multi-feed
strapping must be designed at integration** — do not sign
off EM/IR on the assembly stubs. Foundry sheet-R/EM table
owed. AVSS east return via ldo_avss pad (Mission168)
needs the same check.

## 4. Die-density residual [M coverage, E balance]

Assembly envelope 2.108 mm² of 10.89 mm² die. Rest of die
must average, to hit deck minima: COMP 23.7%, POLY 13.6%,
M1 34.9%, M2 35.4%, M3 34.5%, M4 32.2%, M5 32.7%.
Metal density closure therefore depends on aggressive
fill outside analog/clock + routed digital/SRAM — unproven
until die-level audit at integration. Do not relax analog
keepouts chasing M1.4–M5.4 inside the assembly.

## Honest limits / next steps

1. Not DRC-clean (45); DCF.1a 39 + die metal density open.
2. LVS match vs assumed mapping (VDAC/VCM/CLK-v16 open).
3. Fill coupling, signoff RC/EM/IR, DRM window rules owed.
4. Unpowered-LDO leakage/backfeed sim still owed.
5. Next: die integration (merge digital + pads, PDN
   multi-feed/widen, die fill + density audit), or
   unpowered-LDO sim, or push 167–170 on owner instruction.

## Deliverables
- analog170_fill.gds + analog170_fill.png
- fill170.py, fill170_pass3.py, audit170.py/json
- drc170fill/lvs170fill logs+db, extracted170fill.cir
- analog170_augmented.spice, polygon_check170.py, render170.py
- probe170.py
