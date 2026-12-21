# AFE area reduction — quantified options vs 0.33 mm² keepout (NO FIT CLAIM)

**Status: offline planning only. No layout drawn, no ngspice/solver run,
nothing pushed, F5/REG not adopted. Fit is NOT claimed.**
Sources: `../continuous-c7c8/P4_AFE_FLOORPLAN_033MM2.md`,
`../continuous-c7c8/P5_REUSABLE_IP_CONTRACTS.md`,
`../continuous-c7c8/IP_BACKLOG.md`, `../regulated-bias-p1/REPORT.md`
(REG campaign, 83/84 evals), `../day2-prep/PHYSICAL_PLAN.md`,
`../continuous-prep/C5_OTA_BIAS_LAYOUT_PLAN.md`.
Labels: [M] measured/file-verified · [E] estimate · [P] proposal ·
[U] unknown. All savings below are [E] unless stated; none is layout
evidence.

## 1. The gap to close

| Quantity | Value | Label |
|---|---|---|
| South keepout 1650×200 µm | 0.330 mm² | [M] |
| AFE roll-up | 0.31–0.42 mm², mid ≈0.36 | [E] |
| Gap at mid / at high end | ≈0.030 / ≈0.090 mm² (30 / 90 kµm²) | [E arithmetic] |
| Headroom at low end | ≈0.020 mm² — consumed by AZ/CDS (+0.009–0.015 [E]) alone | [E] |
| Prudent layout target (≤10% reserve for ECO/routing spill) | ≤0.297 mm² [P] ⇒ need ≈63 kµm² from mid, ≈123 kµm² from high | [P/E] |

Component ranges in P4 are correlated planning ranges, **not**
simultaneously-maximal: summing all high ends gives ≈0.47 mm², which
is not the stated roll-up and must not be quoted. Conversely the low
end assumes every unknown (bandgap ~0.075 [U], switches D-27
0.010–0.030 undesigned, comparators 0.010–0.020 [U], routing/guard
20–30%) lands favourably at once. Height (200 µm strip, ~180 µm
usable [E]) binds independently of total area: an option that saves
area but makes a block taller than the strip saves nothing usable.

**Accounting ambiguity to fix before any subtraction [M]:** the P4
roll-up line "bias+replica incr. 0.002–0.020" does not state whether
Rnb/Rpb layout is inside it. Every option below is therefore stated
against an explicit baseline, and options must not be subtracted from
the 0.31–0.42 roll-up until the baseline is restated in writing.

## 2. Options

### O1 — REG replica bias deletes Rnb/Rpb (owner-gated, recentring pending)

REG (diode-replica stacks, no resistor in either bias path) measured
[M, regulated-bias-p1]: gate area OTA+bias 5,107 µm² vs F5 4,474 µm²
resistors excluded; bias_gen is shared ×1 for all six OTAs, so the
gate delta is +633 µm² once, i.e. +1.6–2.5 kµm² layout at the
2.5–4× multiplier [E]. Resistor pair deleted [E, PHYSICAL_PLAN §3]:

| Baseline resistor type | Pair layout [E] | Net REG saving vs that baseline [E] |
|---|---|---|
| ppolyf_u_1k (1000 Ω/sq) | 4–8 kµm² | **+1.5 to +6.4 kµm²** |
| ppolyf_u (350 Ω/sq) | 25–50 kµm² | **+22.5 to +48.4 kµm²** |

So REG is a large area lever **only** if the 350 Ω/sq type was the
real baseline; against a qualified 1k primitive it is nearly
area-neutral (its value is then electrical: resistor-tolerance and
supply-tracking failure classes deleted [M]). Do not book the
22–48 kµm² figure unless the resistor-type decision is recorded.
Recentring W90–120 (vs W60) adds ≤~240 µm² gate [E arithmetic:
ΔW≤60 µm × L4] — negligible area, but see gate in §4.
- Noise/matching risk: replica↔OTA device matching now sets nb
  accuracy (same finger width/orientation/dummies required or the
  mismatch estimate is void [M, REG report]); nb noise measured
  3× lower, PSRR Δnb/ΔVDD 0.00148 vs 0.989 [M] — layout must not
  give this back via nb routing coupling. REG MC σ not measured [M].
- Reliability: deletes resistor TC/voltage-coefficient exposure;
  adds startup/latch exposure (3 ramps PASS schematic [M], PEX
  re-check needed) and ss over-tracking (the W60 FAIL row).
- Evidence needed: recentring re-verify (owner budget), REG mismatch
  MC N≥60 individual decks, replica array layout DRC/LVS/PEX,
  extracted nb noise/PSRR/startup, pb_cascp 1.837→1.383 V
  disposition for any legacy consumer.

### O2 — Capacitor-array dummy/perimeter sharing (largest certain pool)

Int1 arrays: 0.024 mm²/ch [M], 0.072 total; dummy ring costs 3.4×
vs a non-common-centroid array [M]. Implied dummy overhead
≈16.9 kµm²/ch, ≈50.8 kµm² over 3 ch [E arithmetic]. Options:
(a) adjacent channel arrays share one dummy perimeter where slices
abut; (b) Int1+Int2 of a channel in one CC array sharing one dummy
ring (Int2 separately 0.018–0.036 [E]); (c) edge-only dummies on
the strip-boundary sides where guard ring already provides the
environment. Recovering 25% / 40% / 50% of dummy overhead saves
**12.7 / 20.3 / 25.4 kµm²** [E]. Full dummy deletion (50.8 kµm²)
is a theoretical ceiling, **not** an option: it destroys the
matching basis.
- Explicitly rejected: sharing *functional* Cs/Cf/Caz between
  channels — channels sample simultaneously; sharing breaks the
  metrology function and adds cross-channel charge coupling.
- Noise/matching risk: **highest of all options.** Ratio error and
  gradient sensitivity directly enter gain/energy accuracy; dummy-tie
  mesh resistance unextracted [U]; shared perimeter couples channel
  gradients (thermal from SRAM north). Any sharing variant needs
  ratio PEX + mismatch MC vs the unshared array, identical-condition.
- Reliability: low (passive), except dummy-tie electromigration/
  antenna on large tied mesh [U].
- Evidence needed: shared-array test layout DRC/LVS/PEX, ratio and
  fringe vs CP003 precedent (1.99911 nominal [M]), mismatch MC,
  gradient (linear + quadratic) sensitivity, extracted 3-ch sim.

### O3 — Decap sharing / placement under routing

Decap line 0.018–0.030 mm² [E] (supply ~0.018 + bias local
1–5 pF/OTA). Share one centre bias decap at the star point + reduced
per-OTA local decap, and/or MOS decap in otherwise-dead area under
routing channels / beside cap arrays: 30–50% of the line =
**5.4–15.0 kµm²** [E]. Placement-under-routing savings overlap O5 —
count once.
- Noise risk: nb/pb noise and PSRR degrade if local decap shrinks;
  REG nb noise 69.8 µV was measured with Cnb 2 pF [M] — that
  capacitance is part of the result, not free to delete. Supply
  decap reduction interacts with D-31 (supply spectrum unknown [U]).
- Reliability: MOS decap gate-oxide stress/leakage at 3.3 V domain,
  MIM vs MOS choice [U]; decap under phi routing couples clock noise
  into bias — shielding required, which eats the saving.
- Evidence needed: extracted nb noise/PSRR at the reduced decap,
  supply transient/EM-IR of analog rails, D-31 spectrum assumption
  register, oxide-reliability rule check from PDK manual [U].

### O4 — Layout folding / multiplier reduction (OTA cell)

6×OTA gate 22,596 µm² [M arithmetic]; each 0.1× of layout
multiplier = 2.26 kµm² [E]. Folding the OTA cell into two rows
matched to the ~180 µm usable strip height, shared n-wells between
Int1/Int2 of a channel, and abutted identical channel slices could
move a 4.0× outcome toward 3.5× (**≈11.3 kµm²** [E]) — but if the
cell already lands at 2.5× there is nothing to recover. This option
is really "avoid the high end of the multiplier", not a saving
against the low end.
- Matching risk: two-row folding must preserve CC pairs (input
  130/1.8, fold 110/7.9 [M]) and mirror ratio interdigitation
  (3:12); folding across the symmetry axis or rotating pair members
  voids offset σ evidence (0.565–0.614 mV class [M]). Narrower
  fingers than the drawn 10 µm unit change matching/flicker —
  schematic change, re-verify, owner-visible.
- Noise risk: denser cell ⇒ n1/n2 routing shorter (good, Cp budget
  vs 733 fF baseline [M]) but phi/output coupling closer (bad).
- Reliability: well-sharing reduces latch-up spacing margins [U
  rules]; current density in folded supply straps (EM) [U].
- Evidence needed: OTA cell layout DRC/LVS/PEX (Magic; KLayout
  foundry deck blocked, owner gate A3), extracted SC/PM/SNDR-est/
  offset-MC vs F5 acceptance, latch-up/EM rule check.

### O5 — Dummy/guard-ring sharing + routing-channel discipline

Routing/guard/separation is 20–30% of subtotal, 0.052–0.097 mm²
[E] — the second-largest pool. One continuous substrate guard ring
around the AFE strip + shared rings between abutted channel slices
(instead of per-block rings), star nb/pb and shielded phi in
dedicated channels, upper-metal (above M2/M3 obstruction) trunk
routing over cap arrays with shield: reducing overhead by 3 / 5 / 8
points of subtotal (≈0.26–0.37 mm²) saves **≈8–11 / 13–19 /
21–30 kµm²** [E].
- Noise risk: shared guard = shared substrate return; comparator/
  digital switching noise into OTA substrate, channel-to-channel
  crosstalk. Guard sharing between analog and any digital-adjacent
  block is **not** proposed.
- Reliability: latch-up spacing, well separation OTA/comparator/
  bandgap, triple-well availability all [U] until PDK layout manual
  is checked — savings are void if rules force per-block rings.
- Evidence needed: PDK rule extraction (guard/well/latch-up),
  substrate-noise/crosstalk estimate, extracted assembly sim,
  antenna/EM checks on long trunks.

### O6 — Retire [U] estimates by laying out bandgap/switches/comparator first

Bandgap ~0.075 mm² is a single un-laid-out estimate [U] — larger
than the entire mid gap. Comparator 0.010–0.020 and switches
0.010–0.030 are [U]/undesigned. Laying these out (when gates open)
does not "save" area; it converts ±tens of kµm² of uncertainty into
a number, in either direction. Bandgap PNP/resistor folding and
guard/decap sharing with bias_gen are plausible sub-levers [P],
unquantified until drawn. Sequencing these first is the cheapest
way to learn whether O2/O5 matching risks need to be taken at all.

### O7 — Keepout renegotiation (owner gate, not an AFE saving)

Enlarging/moving the south strip is a digital floorplan change with
freeze/A0 impact [M]. Listed for completeness; it closes the gap by
moving the constraint, and must be decided with the freeze decision,
not discovered after layout.

## 3. Stacks (non-overlapping, haircut — still NO FIT CLAIM)

| Stack | Composition [E] | Saving | vs mid 0.36 | vs target ≤0.297 |
|---|---|---|---|---|
| Conservative | O1 (1k baseline) 1.5–6.4 + O2 25% 12.7 + O3 30% 5.4–9.0 + O5 3 pts 8–11, less overlap haircut ~20% | ≈22–31 kµm² | ≈0.33–0.34 — at/over keepout, no margin | short ≈32–41 kµm² |
| Moderate | O1 (1k) + O2 40% 20.3 + O3 40% + O5 5 pts, haircut 20% | ≈35–48 kµm² | ≈0.31–0.33 — inside keepout only if mid estimate is right | short ≈15–28 kµm² |
| Aggressive | O1 (350 Ω/sq baseline) 22.5–48.4 + O2 50% 25.4 + O5 8 pts + O4 11.3, haircut 25% | ≈60–95 kµm² | ≈0.27–0.30 | could reach target — but rests on resistor-type baseline + highest matching/latch-up risks, all unproven |

Reading: the mid gap (≈30 kµm²) is closable on paper by
conservative-to-moderate stacks; the high end (≈90 kµm²) and a 10%
reserve are **not** closable by these levers alone without either
the 350 Ω/sq baseline being real, [U] blocks (O6) landing low, or
keepout renegotiation (O7). AZ/CDS (+9–15 kµm²) or ping-pong
(+30–50 kµm², would break low-end fit [M/E]) consume the
conservative stack entirely — flicker architecture and area cannot
be decided independently. F5-vs-candB (≈26–42 kµm² layout [E]) is
already inside the roll-up basis (F5 sizing assumed) and must not
be double-counted as a new saving.

## 4. Gates and evidence order

1. Owner: REG recentring (W90–120) + re-verify approval; F5/REG
   adoption (A1) — O1 area is not bookable before this, and W60
   must not be adopted as-is (ss+V3.0 SC 503.6 µV FAIL [M]).
2. Restate roll-up baseline (resistor type, what bias line contains)
   — paperwork, no budget; without it every saving is double-countable.
3. PDK layout-rule extraction (guard/well/latch-up/triple-well,
   resistor/decap rules) — bounds O3/O4/O5 before drawing.
4. When layout gate opens: primitives → bandgap/comparator/switch
   cells (O6, retire [U]) → OTA cell (O4) → REG bias cell (O1) →
   cap arrays incl. sharing variant A/B (O2) → assembly PEX (O5).
   Each DRC/LVS/PEX-gated; Magic DRC ≠ foundry signoff (A3).
5. Acceptance per option = identical-condition extracted sim vs
   unshared/unfolded baseline: SC ≤500 µV, PM ≥28°, SNDR-est f0
   ≥85 dB, offset/ratio MC, nb noise/PSRR; FAILs retained.

**Bottom line: options exist that plausibly close the mid-estimate
gap; none is layout-proven, the high end remains open, and fit
inside 0.33 mm² is NOT claimed.**
