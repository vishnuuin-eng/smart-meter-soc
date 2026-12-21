# AEIC physical-constraint schema — reusable layout constraints for sizing/IP

**Status: offline schema + example only. No layout drawn, no tool run,
nothing pushed, F5/REG not adopted. GF180 rule specifics marked [U]
until the PDK layout manual is checked — the schema must abstain,
not invent rules.**
Sources: `../continuous-c7c8/P5_REUSABLE_IP_CONTRACTS.md`,
`../continuous-c7c8/P4_AFE_FLOORPLAN_033MM2.md`,
`../regulated-bias-p1/REPORT.md`, `../day2-prep/PHYSICAL_PLAN.md`,
`../continuous-prep/C5_OTA_BIAS_LAYOUT_PLAN.md`.
Machine-readable example: `physical_constraints_reg_f5.example.json`
(same content as §4, validated as JSON; values are planning
constraints, not foundry rules).

## 1. Purpose and contract

AEIC sizing today optimises schematic PPA; layout then discovers
matching, dummy, guard and parasitic costs that can void the result
(e.g. REG mismatch estimate is void without same-finger/orientation/
dummy replica layout [M]). This schema makes physical constraints a
first-class, versioned input/output of every IP contract (P5):
sizing emits a constraint set with the candidate; layout consumes it;
PEX returns measured parasitics against budgets; the router/evaluator
must **abstain** (not extrapolate) when a constraint is [U] or a
budget is exceeded — same abstention discipline as the Day-2 model
fences. One schema for all IPs (OTA, bias, bandgap, comparator,
switches, regulators); IP-specific content lives in instances.

## 2. Schema (aeic.physical_constraints/1.0)

Top level: `schema`, `ip`, `candidate` (id, status:
research|preferred_research|adopted|rejected, adoption_gate),
`process`, `frame` (keepout, usable height, orientation, abutment),
`matching_groups[]`, `symmetry`, `dummies`, `guard_and_wells`,
`routing[]` (net classes with parasitic budgets), `decap`,
`pex_loop`, `evidence` (required artifacts + acceptance),
`unknowns[]` (each [U] with owner/next action), `provenance`
(source files, hashes when available, labels [M]/[E]/[P]/[U]).

Field rules:
- Every numeric constraint carries `label` (M/E/P/U) and `source`.
  A [U] numeric must be `null` + entry in `unknowns[]`; a guessed
  rule value is a schema violation.
- `matching_groups[]`: `id`, `members[]` (device, W/L, fingers,
  unit_finger_um), `class` (critical_pair|ratio|replica|reference),
  `pattern` (common_centroid|interdigitated|abutted),
  `centroid_axis`, `same_orientation`, `same_environment`
  (well-edge distance, metal coverage, stress keepout),
  `dummy_fingers_each_end`, `max_centroid_offset_um` [P/U],
  `mismatch_budget` (e.g. offset σ, ratio error) + evidence link.
- `symmetry`: axis, mirrored groups, gradient assumption
  (direction/source, e.g. SRAM/digital north [E]), identical
  orientation across instances/channels.
- `dummies`: MOS dummy fingers, cap dummy ring (units, tie net,
  tie-mesh resistance budget), resistor dummy end segments,
  sharing policy (allowed only per AFE_AREA_REDUCTION O2/O5 with
  A/B evidence; default `share: false`).
- `guard_and_wells`: substrate ring (continuous/per-block, tie net),
  n-well ties, well separation between blocks, triple-well
  requirement/availability [U], latch-up spacing [U], stress
  keepout from die/keepout/SRAM edges [U].
- `routing[]`: per net class — `nets`, `max_length_um` [P/U],
  `parasitic_budget` (ΔCp fF, series R Ω, coupling fF), shielding
  (net, sides), forbidden crossings (e.g. phi over n1), star/tree
  topology, layer preference, EM current-density limit [U].
- `decap`: per node capacitance (value is part of measured noise
  results — reducing it re-opens verification), type (MIM/MOS [U]),
  placement (local/shared, max distance to consumer).
- `pex_loop`: extractor + deck version, extracted quantities to
  report explicitly, back-annotation targets, acceptance rows
  (identical-condition vs schematic baseline), iteration cap,
  escalation/abstention rule, FAIL retention.
- `evidence`: DRC (tool + deck; Magic ≠ foundry signoff), LVS, PEX,
  extracted sim matrix, MC (method, N, individual decks), PPA table
  with gate vs layout area separated.

Validation (offline, before any layout): JSON-schema check; every
device in the schematic appears in exactly one matching group or is
declared unmatched with reason; finger widths consistent within a
group (flags the known 11 µm fold-ref vs 10 µm unit inconsistency
[M]); budgets present for every high-Z/bias/clock net; unknowns
non-empty ⇒ status cannot be `adopted`.

## 3. PEX feedback loop (how constraints close)

```
sizing candidate + constraints ──> layout (cell, DRC/LVS)
  ──> PEX ──> report ΔCp(n1), cap ratio, strap R, nb R/C, coupling
  ──> extracted sim, identical rows vs schematic (SC/PM/SNDR-est/MC)
  ──> PASS: constraints+PEX frozen with candidate (provenance)
      FAIL: constraint or sizing revised, FAIL retained, re-loop
            (bounded iterations; cap hit ⇒ escalate to owner)
      [U] rule/budget: ABSTAIN — no layout signoff claim
```
Parasitic budgets are set from sensitivity evidence, not habit:
n1 ΔCp is first-order (Cs/Cf ×0.5 ⇒ SC error 2,836 µV [M]; baseline
Cp ≈733 fF [M]) so its budget must be derived from the SC ≤500 µV
row before layout, and the extracted value reported explicitly.
Router use: layout-aware sizing (IP_BACKLOG P2-16) may consume PEX
deltas as evaluator corrections only with a failing-first holdout,
regime-dependent uncertainty, and abstention outside the fence —
never as a silent fudge factor.

## 4. Example instance — REG replica bias + F5 OTA (research, not adopted)

Key facts encoded [M, regulated-bias-p1 + PHYSICAL_PLAN]: F5 OTA
unchanged; REG deletes Rnb/Rpb, diode-replica stacks nb
(PMOS mirror src 10/2 → NMOS cascode replica 60/4 bulk=source over
NMOS fold replica 22/7.9), pb (NMOS sink 22/7.9 ← PMOS cascode
replica 120/4 bulk=source + PMOS source replica 30/2); nb tt
1.629 V, pb tt 1.383 V, pb_cascp has no current consumer; W60
ss+V3.0 SC 503.6 µV FAIL, W120 probe 412 µV PASS ⇒ cascode-replica
W is a **parameter range 90–120 pending owner-approved recentring**,
not a frozen 60. Atomic swap: all 6 OTAs + shared bias together.

```json
{
  "schema": "aeic.physical_constraints/1.0",
  "ip": "ota_fc_v3 + bias_gen_reg (REG replica)",
  "candidate": {"id": "F5+REG-W90-120-pending", "status": "preferred_research",
    "adoption_gate": "A1 owner; REG recentring re-verify owner budget; W60 not adoptable (ss+V3.0 SC 503.6uV FAIL [M])"},
  "process": {"pdk": "GF180MCU", "layout_manual_checked": false,
    "drc_tool": "Magic 8.3.715 [M]; KLayout foundry deck BLOCKED (A3) - Magic DRC != foundry signoff"},
  "frame": {"keepout_um": [380, 380, 2030, 580], "keepout_mm2": 0.33,
    "usable_height_um": {"value": 180, "label": "E"},
    "instances": "OTA x6 (3ch x Int1/Int2), bias_gen shared x1, atomic swap only [M]",
    "channel_orientation": "identical all channels (gradient tracking) [P]"},
  "matching_groups": [
    {"id": "input_pair", "class": "critical_pair", "pattern": "common_centroid",
     "members": [{"dev": "mp1/mp2", "W_L_um": [130, 1.8], "fingers": "13x10um"}],
     "same_orientation": true, "dummy_fingers_each_end": {"value": null, "label": "U"},
     "mismatch_budget": {"offset_sigma_mV_class": "0.565-0.614 [M]", "evidence": "extracted MC required"}},
    {"id": "fold_pair", "class": "critical_pair", "pattern": "common_centroid",
     "members": [{"dev": "mnf1/mnf2", "W_L_um": [110, 7.9], "fingers": "11x10um"}],
     "note": "flicker+offset dominant [M]; AZ/CDS/chop decision (A4) may add switches on nd1/nd2"},
    {"id": "mirror_ratio", "class": "ratio", "pattern": "interdigitated",
     "members": [{"dev": "mpref/mpout", "W_L_um": [30, 2], "fingers": "3x10um"},
                 {"dev": "mpc1/mpc2", "W_L_um": [120, 4], "fingers": "12x10um"}],
     "ratio": "3:12 unit fingers [M]"},
    {"id": "cascode_pair", "class": "ratio", "pattern": "symmetric_about_axis",
     "members": [{"dev": "mnc1/mnc2", "W_L_um": [40, 4], "fingers": "4x10um"}]},
    {"id": "reg_nb_replica", "class": "replica", "pattern": "abutted_same_environment",
     "members": [{"dev": "pmos_mirror_src", "W_L_um": [10, 2]},
                 {"dev": "nmos_cascode_replica", "W_L_um": ["90-120 pending recentring", 4], "bulk": "source"},
                 {"dev": "nmos_fold_replica", "W_L_um": [22, 7.9]}],
     "replicates": "OTA fold+cascode stack; same finger width/orientation/dummies as OTA devices or mismatch estimate void [M]",
     "finger_width_conflict": "fold ref drawn 2x11um vs OTA 10um unit [M] - unify = schematic change, re-verify OP, owner-visible"},
    {"id": "reg_pb_replica", "class": "replica", "pattern": "abutted_same_environment",
     "members": [{"dev": "nmos_sink", "W_L_um": [22, 7.9]},
                 {"dev": "pmos_cascode_replica", "W_L_um": [120, 4], "bulk": "source"},
                 {"dev": "pmos_source_replica", "W_L_um": [30, 2]}],
     "note": "pb_cascp tt 1.383V, no current consumer [M]; legacy 1.837V disposition required if consumer revives"}
  ],
  "symmetry": {"axis": "OTA vertical centreline [P]",
    "gradient": "thermal from SRAM/digital north [E]; centroid axis aligned accordingly [P]"},
  "dummies": {"mos_dummy_fingers": {"value": null, "label": "U", "next": "PDK rule + MC sensitivity"},
    "cap_dummy_ring": "Int1 CC array 12-unit tied ring exists DRC0/LVS/PEX nominal [M]; sharing default false (O2 A/B evidence required)",
    "resistor_dummies": "none - REG deletes Rnb/Rpb [M]"},
  "guard_and_wells": {"substrate_guard": "continuous ring around AFE strip [P]; per-block vs shared = O5, latch-up rules [U]",
    "nwell_tie": "AVDD [P]", "well_separation_ota_comp_bandgap": {"value": null, "label": "U"},
    "triple_well": {"value": null, "label": "U", "next": "check gf180mcuD availability, do not assume"},
    "stress_keepout_um": {"value": null, "label": "U"}},
  "routing": [
    {"nets": ["n1", "n2"], "class": "high_z_summing", "shield": "quiet analog ground [P]",
     "forbidden_crossings": ["phi1", "phi2"],
     "parasitic_budget": {"delta_Cp_fF": {"value": null, "label": "U",
       "derive_from": "SC<=500uV sensitivity; baseline Cp 733fF [M]; Cs/Cf x0.5 => 2836uV [M]"}}},
    {"nets": ["nd1", "nd2", "na"], "class": "internal_high_z", "shield": "quiet [P]",
     "note": "branch-chop switches would land here (A4-gated, unapproved)"},
    {"nets": ["nb_cascn", "pb_cascp"], "class": "bias_star", "topology": "star from shared bias_gen [P]",
     "shield": true, "budget": "extracted R/C + noise/PSRR re-check; REG nb noise 69.8uV @Cnb2p [M]"},
    {"nets": ["phi1", "phi2"], "class": "clock", "routing": "orthogonal + shielded, matched load [P]"},
    {"nets": ["AVDD", "AVSS"], "class": "supply", "topology": "star [P]",
     "em_limit": {"value": null, "label": "U"}}
  ],
  "decap": {"nb_local_per_ota_pF": {"range": [1, 5], "label": "E"},
    "note": "capacitance is part of measured REG noise result; reduction re-opens verification (O3)"},
  "pex_loop": {"report_explicitly": ["delta_Cp_n1", "cap_ratio", "dummy_tie_mesh_R", "nb_routing_R_C", "phi_coupling"],
    "acceptance_identical_rows": {"SC_uV_max": 500, "PM_deg_min": 28, "SNDR_f0_dB_min_est": 85,
      "also": "offset/ratio MC, nb noise/PSRR, startup ramps, Int2+comparator OP"},
    "iteration_cap": {"value": null, "label": "P", "next": "set at layout-gate opening with owner budget"},
    "on_fail": "retain FAIL, revise constraint/sizing, escalate at cap; optimizer never certifies own output",
    "on_unknown_rule": "ABSTAIN - no signoff claim"},
  "evidence_required": ["primitive qual (pos/neg DRC)", "cell DRC/LVS/PEX", "extracted sim matrix",
    "REG mismatch MC N>=60 individual decks [M gap]", "PPA gate vs layout area separated"],
  "unknowns": ["PDK guard/well/latch-up/triple-well/stress/EM rules", "dummy counts",
    "n1 delta-Cp budget value", "decap type MIM vs MOS", "KLayout foundry DRC (A3)"],
  "provenance": {"sources": ["regulated-bias-p1/REPORT.md", "day2-prep/PHYSICAL_PLAN.md",
    "continuous-c7c8/P4_AFE_FLOORPLAN_033MM2.md", "continuous-prep/C5_OTA_BIAS_LAYOUT_PLAN.md"],
    "labels": "M measured / E estimate / P proposal / U unknown"}
}
```

## 5. Reuse rules

- New IP (switches, comparator, bandgap, regulator, amp variant):
  instantiate this schema at contract time (P5), before sizing;
  interface pins/bias/clocks/cap loads frozen in the contract.
- Variant = parameter change + constraint diff + re-verify matrix;
  never a silent fork. Constraint-set version travels with the
  candidate id and CPA telemetry event.
- A constraint relaxed for area (O2/O3/O5 sharing) requires A/B
  identical-condition evidence and is recorded as a diff with
  risk owner — matching/reliability trades are owner-visible.
- Process port (e.g. TSMC180 study, parked): schema ports, every
  [M] rule value resets to [U] until re-extracted for that PDK.
