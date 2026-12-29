# Mission132 POR + bias + clockgen bottom-up layout
2026-12-29, GF180MCU 5LM. No push, production HOLD, AFE not
closed, 0 fully qualified. Gates ≤105°C. POR42 not executed.
Bottom-up continues: BG121 → PGA124 → Int/COMP128 → LDO131 →
POR/bias/clock132 → floorplan from real sizes next.

## Blocks [M]
- **POR132** `por/` (por091_cmp + brownout093 unmasked;
  bias_valid FSM094 RTL excluded): 229.6×162.0 µm =
  **37,195 µm²**, AR 1.42. Ratio-8 pair Xa at centroid of
  8×Xb fingers, brownout pair ABBA, divider 595:405 exact.
  DRC geometry 0 (8 density), LVS deep 5LM match.
  Sim: por assert Δ 285–343 mV (091 range 239–458 PASS),
  hyst 23.8–33.7 mV; bo up 3.003 V all corners (ratio-exact
  1.216/0.405 under this TB; below 093 reported 3.024–3.036,
  definition difference noted, not tuned), bo dn
  2.895–2.933 V, hyst 69.7–107.7 mV (below 102–155 except
  ss105). Idd 3.1–4.4 µA. PEX-est [E lumped] tran +1.7 µs
  ramp-referred delay, DC unchanged.
- **BIAS132** `bias/` (bias049, fixtures external, kscale
  layout-independent): 128.4×134.5 µm = **17,270 µm²**,
  AR 0.96. Xsrcnb/Xdiodeb ABBA, Rnb drawn 89,999 Ω exact,
  Cnb 10 pF 2×50×50 MIM. DRC geometry 0 (7 density),
  LVS match. PEX-est DC deltas ≤0.35 mV, ΔIdd 0; anchor
  Idd 32.5 µA k1 / 65.0 µA k2. Flag: k2 nb_cascn
  2.0–2.24 V schematic behaviour, system acceptance owed.
- **CLK132** `clock/` (clockgen093 expanded, 122 MOS +
  15 MIM): 96.0×410.1 µm = **39,370 µm²**, AR 4.27 tall
  shielded-digital-edge strip (owner Mission117 rule).
  10 identical delay units, pb/nb shielded trunks.
  DRC geometry 0 (14 density), LVS match. Sim iref12.5 µA
  tt27 PEX-est divA 23.7/23.0, cmdB 54.0/55.6, chbr
  70.1/69.0, divB 76.6/78.4 ns vs intent 25.5/59.5/79.5/85
  (faster; iref centring 10–12.5 µA DLL decision owed);
  en=0 all outputs 0.000 V. PEX-est slows taps ~+15%.

## Area ledger (real drawn sizes)
POR+bias+clock = 93,835 µm². Cumulative analog:
BG x2 834k + PGA×3 344.6k + ADC(Int1/2/COMP)×3 330.3k +
LDO 288.2k + POR/bias/clock 93.8k = **1.891 mm²** before
inter-block routing, PGA clockgen/bootstrap drivers,
trim/clock distribution and decap. 1.50 mm² trial keepout
is exceeded by 0.39 mm² — floorplan redo + area decision
(die/keepout/SRAM trade) is the next owner-visible step.

## Retained
Density fill owed all three; lumped-cap PEX-est only [E],
no signoff RC/MC/noise post-layout; nt1 export, DLL/iref
centring, v16 source, bias k2 nb_cascn acceptance,
bo hysteresis corner spread; EM/IR not run (µA-class);
owner craft accept/reject on drawings pending.
Next: floorplan from real sizes (clockgen at shielded
digital edge), then area decision. Staged local, no push.
