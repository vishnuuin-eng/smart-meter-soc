# Smart-meter dependency graph + critical path — updated (REG recentring era)

**Status: offline planning only. No ngspice/solver run, nothing pushed,
no adoption/freeze/signoff/compliance claim. FAILs retained:
fnoicor=1 SNDR ≈78.8 dB, 20 mV ≈67.9 dB, REG W60 ss+V3.0 SC
503.6 µV, DRT not converged.**
Supersedes the graph in `../continuous-c7c8/SMART_METER_DEPENDENCY_GRAPH.md`
by adding the executed REG campaign (`../regulated-bias-p1/REPORT.md`,
83/84 evals, CONDITIONAL_PASS research) and this package's physical
work. Node key: [O] owner-gated · [L] live budget · [P] prep
authorized · [X] external · [M] measured. A -> B: B cannot close
before A.

## 1. What changed since the c7c8 graph

- C1 regulated/replica bias **executed** within cap: resistor-tolerance
  and supply-tracking failure classes deleted [M]; REG is the
  production-direction fix, **not adopted**. New gate: **recentring**
  — W60 fails ss+V3.0 (503.6 > 500 µV [M]), W120 probe passes
  (412 µV, 2 decks, not a re-verify [M]); recommendation W90–120 +
  bounded re-verify under **new** approval; do not adopt W60 as-is.
  REG mismatch MC σ still unmeasured [M]; pb_cascp 1.837→1.383 V
  disposition open if a legacy consumer revives.
- Physical: AFE 0.31–0.42 vs 0.33 mm², **no fit claim**; quantified
  levers + constraint schema in this package
  (`AFE_AREA_REDUCTION.md`, `PHYSICAL_CONSTRAINTS_AEIC.md`).
  REG area saving is baseline-dependent (1.5–6.4 kµm² vs 1k-resistor
  baseline; 22.5–48.4 vs 350 Ω/sq [E]) — roll-up baseline restatement
  is now an explicit predecessor node.

## 2. Graph (text)

```
ANALOG / AFE
[O] REG recentring W90-120 + re-verify [L] ─> REG MC sigma [L] ─┐
[O] A1 F5+REG adoption (atomic 6xOTA+shared bias) <────────────┘
        ├─> AFE bias freeze ─> OTA/REG layout+PEX ─> analog signoff
        ├─> switches D-27 design [L] ─> AFE integration (extracted)
        └─> area stack decision (O1-O7) ─> floorplan freeze
[O] A4 flicker policy/foundry query ─> [O] flicker arch (AZ/CDS pref,
        branch-chop contingent) ─> RTL timing change ─> freeze impact
        └─> fnoicor=1 SNDR claim (D-30)   [20mV FAIL: separate disposition]
[O] A5 amplitude/spec freeze (D-17) ──────> ADC qualification gate
comparator noise/MC [P contract] ─┐
supply PSRR D-31 + spectrum [P] ──┼─> AFE error budget ─> SNDR margin claim
bandgap/bias PSRR + layout [U area]┘
cap matching/PEX qual [P] ─> ratio/energy accuracy claim
sensor phase/gain data [X] (D-07) ─> accuracy claim

DIGITAL / PHYSICAL
[O] A2 RTL freeze sign ─> [L] A0 routing (240min cap, DRT<=2 iters)
        ─> DRT converge to 0 (259@iter4 preserved [M]; 231 UNVERIFIED)
        ─> STA/DRC/LVS ─> PDN/PSM (D-11) ─> EM/IR+DFM ─> digital signoff
[O] A3 KLayout install ─> foundry-deck DRC (else Magic-only, labelled)
keepout renegotiation (O7) ─> digital FP change ─> invalidates freeze cand.
NOTE: flicker arch (AZ/chop) = RTL timing change => sequence vs A2;
      REG/F5 analog change does NOT invalidate freeze candidate [M].

COMPLIANCE / SECURITY / MANUFACTURING
[X] A6 licensed standards (IS 16444/15959 etc) ─> D-06 numeric limits
        ─> D-16/D-17 dispositions ─> BIS type-test readiness (no claim)
[O] key provisioning/OTP (D-09) ─┐
[O] overlay auth (D-20/D-29) ────┼─> production security signoff
power-fail trigger (D-24) + POR/LDO/PSU interface ─> data-integrity claim
ESD/pad ring + IO cells (GF180 product pins; TT pads don't transfer)
        ─> latch-up/EM ─> package/pinout freeze
test/trim access (bandgap trim, cal persistence D-15 done) ─>
        production test plan ─> yield/DFM ─> manufacturing readiness
[X] foundry/assembly/test capacity + cost at volume ─> production (A7)

AEIC PLATFORM (parallel, Master Plan v1.1 unchanged)
C2 router wiring + abstention [P] ─> blind live holdout [L] ─> G0 [O]
py3.13 rerun [O/X] ─> RD-011B sign-off ─> RD-012 [O, HOLD]
physical-constraint schema (this pkg) ─> layout-aware sizing (needs PEX data)
```

## 3. Critical paths (longest chains; owner gates dominate)

1. **Analog closure (product-critical):** REG recentring approval →
   re-verify + MC → A1 adoption → bias/area/floorplan freeze →
   layout/PEX (OTA, REG, caps, bandgap) → D-27 switches → extracted
   AFE sim → analog signoff. Feeders comparator noise, D-31 PSRR,
   cap matching must land before any SNDR-margin claim. Flicker
   chain (A4 → architecture → RTL timing) gates the fnoicor=1 claim
   independently and, if AZ/chop is chosen, re-opens the freeze
   candidate — so A4 sequencing vs A2 is a near-term decision even
   if implementation is later. Area: mid gap closable on paper,
   high end/reserve not (see AFE_AREA_REDUCTION §3); AZ/CDS area
   (+9–15 kµm² [E]) couples flicker and floorplan decisions.
2. **Digital closure:** A2 signing → A0 → DRT convergence to **zero**
   (unproven; do not cite 231) → STA/DRC/LVS/PDN/EM-IR/DFM. Nothing
   live starts before A2. A3 KLayout is a side branch (Magic path
   exists, but Magic DRC ≠ foundry signoff — final DRC credibility
   depends on A3 or an equivalent foundry-deck run).
3. **Compliance:** A6 licensed texts → numeric limits → spec
   dispositions → BIS type-test readiness. Longest external lead
   time; only procurement starts the clock. No compliance, accuracy
   or SNDR-spec claim before A5/A6/D-07 close.
4. **Security + manufacturing readiness (often-started-late chain):**
   OTP/key provisioning (D-09), overlay authentication (D-20/D-29),
   power-fail/POR/LDO interface (D-24), ESD/pad/IO + latch-up,
   test/trim + production test plan, DFM/yield, package, foundry/
   assembly capacity. Several items (ESD/pad ring, POR/LDO, test
   access) are **layout-affecting**: if they are not in the floorplan
   before AFE/digital freeze, they become ECOs. They are currently
   backlog (IP_BACKLOG P1), not designed — this is the largest
   schedule risk that is invisible in the analog/digital graphs.
5. **AEIC platform:** C2 [P, ready now] → blind holdout [L] → G0 [O];
   RD-012 additionally on py3.13 + sign-off. Platform work must not
   consume product-gate budget without owner allocation.

## 4. Ready now within existing authorization (offline/prep, no new budget)

C2 router wiring + abstention test; C3 contracts (switches/
comparator/bandgap); roll-up baseline restatement (resistor type,
bias-line contents); PDK layout-rule extraction list (guard/well/
latch-up/triple-well/EM/decap) as a checklist; A0 dry-run
re-verification prep; EM/IR+DFM checklists; security/manufacturing
readiness checklist (ESD/pad, POR/LDO, test/trim, OTP) as contracts;
standards procurement pack preparation (not purchase).

## 5. Owner decisions — consolidated (none taken here)

| # | Decision | Unblocks | Cost of deciding late |
|---|---|---|---|
| A1 | Adopt F5+REG (atomic swap) vs candB fallback — only after recentring re-verify | bias/floorplan freeze, layout | layout cannot start on a moving schematic |
| REG-R | Approve recentring W90–120 bounded re-verify + REG MC (new live budget; 83/84 prior cap spent, 1 eval unspent does not carry) | A1 | W60 FAIL row stands; adoption blocked |
| A4 | Flicker policy: must fnoicor=1 be met by design? foundry query | flicker arch, area stack, freeze sequencing | AZ/chop late = RTL + floorplan rework |
| A5 | Amplitude/spec freeze (D-17); 20 mV disposition | ADC qual gate | SNDR claims unstatable |
| A2 | Sign RTL freeze → A0 routing launch | digital closure | DRT convergence unproven indefinitely |
| A3 | KLayout privileged install | foundry-deck DRC | signoff DRC credibility gap |
| A6 | Licensed standards purchase | numeric limits, BIS path | longest external lead time |
| SEC | Key provisioning/OTP + overlay auth architecture (D-09/D-20/D-29) | production security | layout/test ECO if late |
| MFG | ESD/pad/IO, POR/LDO/PSU, test/trim, package direction | manufacturing readiness | floorplan ECO if late |
| AREA | Area stack risk appetite (cap-dummy/guard sharing) vs keepout renegotiation (O7) | floorplan freeze | matching risk taken by default, unrecorded |
| A7/A10/A11/A12 | Production; RD-012 (HOLD); G0; resume 3-hourly job (paused) | — | unchanged gates |

Sequencing recommendation [P]: REG-R + A4/A5 disposition first
(they jointly determine schematic, RTL timing and area), A6
procurement in parallel (external clock), SEC/MFG contracts before
any floorplan freeze, A2 signing only with flicker sequencing
explicit. Until then: prep-only nodes in §4, FAILs retained, no
fit/signoff/compliance claim.
