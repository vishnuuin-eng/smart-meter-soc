# AFE area baseline record — DRAFT for owner signature (fillable)

**Status: UNSIGNED DRAFT. No baseline is adopted by this document.**
Offline paperwork only; no fit claim; adoption HOLD unchanged.
Frame [M, offline2]: R0 nominal **396.89** kµm², keepout 330.0,
usable/reserve 297.0; gap +66.89 / +99.89. Only Int1 row (72.07)
is [M]; bandgap 75.0 is a point [U]. Saving stacks (conservative
22–31, moderate 35–48, aggressive 60–95 [E]) may be subtracted
**only** from the baseline variant signed below, aggressive only
from a 350 Ω/sq variant. Tick one box per decision; "defer" is a
valid signature — it records that the swing stays open.

## D1 — Bias resistor type (F5 Rnb/Rpb pair, if F5 reading used)
Swing at stake: pair area 4–8 (1k) vs 25–50 (350 Ω/sq) [E];
O1 REG saving bookable +1.5–6.4 vs +22.5–48.4 [E].
- [ ] ppolyf_u_1k (1 kΩ/sq class)
- [ ] ppolyf_u 350 Ω/sq class
- [ ] other: ____________  sheet R ____ Ω/sq, source ________
- [ ] defer — no O1 saving may be booked until signed

## D2 — Bias-row contents (R0 bias row nominal 11.0, range 2–20 [E])
- [ ] Rnb/Rpb pair INCLUDED in the 11.0 (delta vs R0 = 0)
- [ ] pair EXCLUDED → add D1 area: total 400.9–404.9 (1k) or
      421.9–446.9 (350), gap vs keepout +70.9–74.9 / +91.9–116.9
- [ ] REG replica increment (+633 µm² gate [M], +1.6–2.5 layout
      [E]) INCLUDED / [ ] EXCLUDED → total 398.5–399.4
- [ ] C05-vs-F5 delta (+863 µm² gate once, shared bias [M];
      +2.2–3.5 layout [E]) INCLUDED / [ ] EXCLUDED
- [ ] defer

## D3 — Routing-overlap reading (routing/guard line 79.38 [E];
OTA non-gate allowance ceiling 50.84 [M arithmetic])
- [ ] A: overlap 46.5% of routing (36.89) — stated mid ~360,
      leaves 13.95 for all OTA dummies/wells/spacing
- [ ] B: routing fraction 13.4% of subtotal — stated mid ~360
- [ ] C: subtotal 288.0 correlated-low — stated mid ~360
- [ ] OVL-0 disjoint (R0 as defined): total 396.89, gap +66.89
- [ ] OVL-25 / [ ] OVL-45 / [ ] OVL-50: total 377.04 / 361.17 /
      357.20, gap +47.04 / +31.17 / +27.20 (still no fit)
- [ ] other overlap ____% , justification ____________________
- [ ] defer — historical 0.31–0.42 roll-up is not a baseline

## D4 — Coupled records (same signature session, optional)
- [ ] POR/LDO/RTC inside AFE keepout: yes / no / defer
      (each 10 kµm² inside ≈ +12.5 total at 25% routing [P])
- [ ] AZ/CDS adder (+9–15 [E], flicker-gated): in / out / defer
- [ ] Floorplan default: west-shared / centre-shared (name
      centred sub-block: ________) / defer
- [ ] O7 keepout renegotiation sized to signed baseline + named
      adders: width / height / defer (nominal needs +554.9 µm
      width or +60.5 µm height [M arithmetic])

## Resulting signed baseline (fill after D1–D3)
Baseline variant name: ____________  Total ______ kµm²
Gap vs keepout ______  Gap vs usable/reserve ______
Stacks permitted against it: ______________________________
Explicitly NOT claimed: fit, adoption, signoff.

Owner signature: __________________  Date: __________
Recorded by (parent, into CURRENT_STATE): [ ] done, commit ______
