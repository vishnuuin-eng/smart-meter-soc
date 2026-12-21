# Mission slice C — layout primitive prep + AEIC/IP/physical/smart backlog

**Offline authorized prep only. No layout drawn, no KLayout install,
no live run, no push, no fit/adoption/signoff claim.**
Context: smart `a0eaeda`, AEIC `6daca23` (per task). Proposals
REG248 / AZ60 / blind18 **NOT approved** — referenced as gates only,
no budget spent or repurposed. Inputs read:
`../continuous-prep/C5_OTA_BIAS_LAYOUT_PLAN.md`,
`../continuous-next-physical/*` (AFE_AREA_REDUCTION,
PHYSICAL_CONSTRAINTS_AEIC, SMART_CRITICAL_PATH),
`../continuous-c7c8/IP_BACKLOG.md` + `SMART_METER_DEPENDENCY_GRAPH.md`,
plus C3 contracts and P4 for the registry/floorplan detail.
Labels [M]/[E]/[P]/[U] as in sources. FAILs retained: fnoicor=1
SNDR ≈78.8 dB, 20 mV ≈67.9 dB, REG W60 ss+V3.0 SC 503.6 µV, DRT not
converged, AFE fit unproven.

Deliverables: this report · `PRIMITIVE_QUAL_MATRIX.md` ·
`REGISTRY_GAPS.md` · `area_ledger.py` + `test_area_ledger.py`
(10 tests, all pass) + `results.json`.

## 1. Primitive qualification (summary; matrix is the deliverable)

Checklist order: qualify_env gate (E1–E6: pinned/hashed tools,
known-good Int1 array re-run, known-bad mutation must flag) →
primitives → cells → assembly. Each primitive gets positive tests
(must pass DRC/LVS/PEX) **and negative tests** (one deliberate
mutation each; deck/extractor/audit must flag it — a silent pass is
a qualification FAIL). Rule IDs are [U] until the PDK layout manual
is checked; the matrix names rule classes and abstains on numbers.
Magic DRC ≠ foundry signoff (KLayout A3 blocked) on every row.

| Primitive | State today | Qual focus |
|---|---|---|
| ppolyf_u_1k | NOT qualified [M]; ppolyf_u 4×114 PASS [M] | squares→PEX R, folded variant, flavour-recognition negative test (R-N6); TC/VC/matching stay [U] |
| Int2 unit cap | PCell regen required, no hand-scale [M] | ratio/fringe/bottom-plate like Int1 1.99911 precedent; shared-perimeter A/B (O2) |
| PNP CC array 1:8 | not drawn [M] | centroid verified from extraction, strap-R asymmetry, tie continuity; retires part of bandgap [U] area |
| MOS matched array | template prep [P]; 11 µm vs 10 µm finger defect known [M] | CC/ratio/replica templates + scripted audits (orientation, finger width, environment, phi-over-n1) — DRC cannot see matching intent |
| Dummy-tie mesh | R unextracted [U] | per-unit mesh R vs pre-derived budget; single-point-tie and floating-dummy negative tests |

Sequence when owner opens layout gate: MOS template + dummy tie
(gate OTA/REG cell) → PNP + Int2 cap (retire [U] areas) →
ppolyf_u_1k only if resistor baseline survives REG decision.

## 2. AFE strip floorplan sketch + area ledger (NO FIT CLAIM)

Method (`area_ledger.py`, auditable): keepout [380,380]–[2030,580] µm
= 0.330 mm² [M]; usable height 180 µm [E] ⇒ usable strip area
0.297 mm². Each block shelved at minimum width = area/180 µm (Int1
at drawn 154×156 µm [M]), shared blocks first, then ch-V/I/N
identical. Routing/guard is an area line, not placed. Overflow is
reported, never squeezed.

### Ledger (kµm²; ranges [E]/[U] per C5/P4)

| Scenario | Subtotal | +routing/guard | Total mm² | vs keepout | vs stated roll-up |
|---|---:|---:|---:|---:|---:|
| low | 261.0 | 52.2 (20%) | 0.313 | −16.8 | 0.31 (+3.2) |
| nominal (midpoints) | 317.0 | 79.3 (25%) | **0.396** | **+66.3** | 0.36 (**+36.3**) |
| high | 373.0 | 111.9 (30%) | 0.485 | +154.9 | 0.42 (+64.9) |

**Finding 1 — stated mid does not reconcile.** Sum-of-midpoints is
0.396 mm², not the stated ~0.36 mid. Sensitivity: if half the
routing/guard line is already inside the 2.5–4× OTA multiplier
(which claims dummies/guard/routing), nominal = 0.357 ≈ stated mid;
if all of it is, 0.317. So the stated roll-up implicitly assumes
~45% overlap or correlated-low landings — plausible, but unstated.
Until the baseline is restated in writing (resistor type, what the
bias line contains, routing overlap), **no saving stack may be
subtracted from 0.31–0.42** (AFE_AREA_REDUCTION §1 warning, now
quantified). High-end 0.485 is the simultaneously-maximal sum the
sources say not to quote as the roll-up; it is shown only as the
arithmetic bound.

**Finding 2 — nominal overflow is arithmetic, not sketch artifact.**
Nominal subtotal alone (317 kµm²) exceeds usable strip area
(297 kµm²) before any routing/guard. Nominal shelf width 1823 µm vs
1650 µm strip ⇒ 173 µm east overflow, routing unplaced. Low
scenario shelf fits width (1512 µm) but total 0.313 still leaves no
10% reserve (target ≤0.297) and requires every [U]/undesigned block
(bandgap 75 [U], switches D-27, comparators) at its low end at once.

### Coordinate sketch, nominal (µm; y 390–570 usable band)

```
x380        797  858    991   1145 1195   1330 1358 1395 ... 2030|2203
| bandgap   |bias|decap |ch-V Int1|Int2|OTA x2|comp|sw | ch-I ... |ch-N overflow
| 416.7 w   |61.1|133.3 | 154x156 |50.0|135.2 |27.8|37.0| identical |173 um past edge
```
Full rect list in `results.json` (`sketch_nominal`): shared
380–991, ch-V 991–1395, ch-I 1395–1799, ch-N 1799–2203 (OTA/comp/
switches past the 2030 east edge). Channel slices are identical by
construction (404 µm each nominal) — gradient/matching discipline
preserved in the sketch; shared-west placement keeps nb/pb star
short to ch-V and longest to ch-N, a routing asymmetry the real
floorplan must disposition (centre-shared per P4 trades star length
against channel-slice contiguity; sketch does not decide it).

**Finding 3 — documented saving stacks do not close the nominal
gap.** Against nominal gap +66 kµm² (keepout) / +99 kµm² (reserve):
conservative 22–31 and moderate 35–48 kµm² [E] close neither;
aggressive 60–95 rests on the 350 Ω/sq resistor baseline and still
does not close reserve. They close the *stated-mid* gap (~30 kµm²)
only if that baseline is restated and defended. Unapproved adders
make it worse: AZ/CDS +9–15, ping-pong +30–50 kµm² [E] — flicker
architecture (A4) and area remain one decision, and AZ60 is not
approved.

Levers in evidence order: (1) restate baseline (paperwork, now);
(2) lay out bandgap/comparator/switches first when gate opens to
retire [U] (O6) — bandgap 75 kµm² [U] alone exceeds the nominal
keepout gap; (3) cap-dummy sharing A/B (O2, highest matching risk);
(4) guard/routing discipline (O5, void if PDK rules force per-block
rings [U]); (5) keepout renegotiation (O7, owner + freeze impact).

## 3. AEIC registry gaps (summary; specs are the deliverable)

`REGISTRY_GAPS.md`: 15 register-ready specs, **none registered** —
GAP-SW-01..05 (Ron(Vin), settling, charge injection, feedthrough/
leakage, level shifter), GAP-BG-01..05 (Vref/TC, servo σ, noise,
PSRR(f), mirror ΔI/I), GAP-CMP-01..05 (delay/τ, metastability,
noise-vs-offset, kickback, energy). Each: form, variables/units,
domain fence with abstention outside, voiding assumptions,
failing-first blind holdout (fit/holdout disjoint by geometry/
corner, model hashed before holdout), error metric + provisional
threshold [P]. Registration order: bandgap → comparator → switches
(blocked on D-27 design itself — equations cannot register before a
switch exists) → noise/PSRR/metastability (blocked on fs/spectrum
[U]). All live evidence budgets unapproved.

## 4. Updated dependency critical path

Supersedes nothing; adds this slice's nodes to
`continuous-next-physical/SMART_CRITICAL_PATH.md`. [O] owner ·
[L] live budget · [P] prep authorized · [X] external · [M] measured.

```
ANALOG / AFE
[O] REG248? recentring+re-verify [L] ─> REG MC sigma [L] ─┐
[O] A1 F5+REG adoption (atomic 6xOTA+shared bias) <───────┘
        ├─> bias/floorplan freeze ─> layout/PEX ─> analog signoff
        └─> area-stack decision (O1-O7) ─> floorplan freeze
baseline restatement [P, this slice §2] ─> any saving subtraction
primitive qual matrix [P done] ─> qualify_env+primitives [L/layout gate]
        ├─> MOS template+dummy tie ─> OTA/REG cell
        ├─> PNP CC + Int2 cap ─> bandgap/Int2 [U] area retired (O6)
        └─> ppolyf_u_1k (only if resistor baseline survives REG)
[O] A4 flicker policy ─> [O] AZ/CDS/chop arch (AZ60 NOT approved)
        ├─> RTL timing change ─> freeze sequencing vs A2
        └─> +9-15 kum2 area adder ─> area-stack decision (coupled)
switches D-27 design [L] ─> GAP-SW registration ─> AFE integration
comparator noise/kickback [P spec] ─┐
bandgap PSRR/noise/MC [P spec] ─────┼─> AFE error budget ─> SNDR claim
supply PSRR D-31 + spectrum [P] ────┘
[O] A5 amplitude/spec freeze ─> ADC qual gate; 20mV FAIL disposition

DIGITAL / PHYSICAL
[O] A2 RTL freeze sign ─> [L] A0 routing ─> DRT converge to 0
        (259@iter4 preserved [M]; 231 UNVERIFIED) ─> STA/DRC/LVS/PDN
[O] A3 KLayout install ─> foundry-deck DRC (else Magic-only, labelled)
keepout renegotiation O7 ─> digital FP change ─> freeze impact

AEIC PLATFORM (Master Plan v1.1 unchanged)
registry-gap specs [P done] ─> fit sets [L] ─> blind holdout [L]
        (blind18 NOT approved) ─> registration rows that pass
C2 router wiring [P] ─> blind live holdout [L] ─> G0 [O]
py3.13 rerun [O/X] ─> RD-011B sign-off ─> RD-012 [O, HOLD]
physical-constraint schema ─> layout-aware sizing (needs PEX data)

COMPLIANCE / SECURITY / MFG (unchanged, longest external lead)
[X] A6 licensed standards ─> D-06 limits ─> BIS readiness (no claim)
[O] OTP/key + overlay auth; ESD/pad/IO; test/trim ─> floorplan ECO
    risk if not contracted before freeze
```

Critical paths, in order of owner-gate leverage:
1. **Analog:** REG recentring approval → re-verify + MC → A1 →
   bias/area/floorplan freeze → primitive qual → layout/PEX →
   D-27 → extracted AFE → signoff. New predecessor from this slice:
   baseline restatement before area-stack decision; primitive
   matrix removes prep from the path once the gate opens.
2. **Flicker/area/freeze triangle:** A4 decides AZ/CDS (+area,
   +RTL timing) vs branch-chop vs policy change; it couples to
   both the area stack and A2 sequencing — decide disposition
   before either freeze, implementation can follow.
3. **Digital:** A2 → A0 → DRT zero (unproven) → STA/DRC/LVS/PDN;
   A3 side branch for DRC credibility.
4. **Compliance:** A6 procurement starts the only external clock.
5. **AEIC:** gap specs ready; every registration row waits on a
   live budget + blind holdout; platform must not consume
   product-gate budget without owner allocation.

Ready now (no new budget): baseline restatement drafting, PDK
rule-extraction checklist, C2 router wiring, A0 dry-run prep,
SEC/MFG contracts, standards procurement pack. Blocked on owner:
REG248/AZ60/blind18, A1, A4, A5, A2/A0, A3, A6, RD-012, G0,
3-hourly job (paused). Nothing in this slice starts any of them.
