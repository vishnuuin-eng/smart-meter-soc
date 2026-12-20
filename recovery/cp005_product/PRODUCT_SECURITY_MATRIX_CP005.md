# CP005 stream C — Product / security matrices

Product baseline (provisional, owner approval pending, CP004):
single-phase direct-connected GF180, **Class 1 target (not a
claim)**, 230 V / 50 Hz / 10(60) A to evaluate, active-energy
billing, reactive informational, DLMS/COSEM, internal
load-switch interface. Standards editions as identified CP004;
**no numeric limit is asserted anywhere below — every limit is
TBD-licensed-text.** No procurement, no irreversible action.

## 1. Standards applicability + requirements matrix

Clause numbers are deliberately not cited from memory/search:
topic-level rows only, clause/limit columns to be filled from
licensed text at purchase (D-06). "Design evidence" = what
exists today; it is not compliance.

| Standard (edition) | Applies? | Requirement topics (clause TBD-licensed) | Limit | Design evidence today | Gap |
|---|---|---|---|---|---|
| IS 16444 Pt1:2015, reaff.2020, 4 amdt (Amdt4 verify at purchase) | YES — primary, direct-connected Class 1/2 + load switch | Accuracy vs current/PF/temp/voltage/freq; starting current; no-load/creep; insulation & impulse; EMC; climatic; display; load-switch behaviour; anti-tamper events | TBD-licensed | R-EN budget 0.454% vs proposed internal 0.5% (conditional, inherited); creep flag+threshold register (value unconfirmed, D-14/D-28); neutral-current tamper compare; relay interface RTL | Licensed limits; sensor phase/gain + bandgap TC dominate budget (D-07); creep-Q asymmetry (fw patch proposed CP005); no EMC/insulation evidence (board-level) |
| IS 15959 Pt1:2011 Amdt6 | YES — DLMS/COSEM companion, static meters | COSEM object model, association, security suites, data exchange | TBD-licensed | DLMS HDLC+GET, association LLS/HLS-GMAC, security suite 0 crypto, profile/block/SET paths (host+overlay tested) | Conformance test vs licensed profile; keys in NOR (D-20) |
| IS 15959 Pt2:2016 Amdt3, reaff.2021 | YES if "smart meter" claimed | Smart-meter companion profile: load profile, events, disconnect, comms | TBD-licensed | Load profile in SPI flash, event/tamper counters, relay control | Profile completeness vs licensed text; comms physical layer undecided (D9) |
| IS 13779:2020 (2nd rev) | REFERENCED — general static watthour reqts | General construction/accuracy/test framework as invoked by IS 16444 | TBD-licensed | — | Confirm invocation chain from licensed IS 16444 text |
| IS 16444 Pt2:2017 / IS 15959 Pt3:2017 | NO (transformer-operated variant only) | — | — | Internal CT sensor ≠ transformer-operated product | Revisit only if variant approved |
| IEC 62052-11:2020 / 62053-21:2020 | CONDITIONAL — IEC/export route | General reqts; active-energy class accuracy | TBD-licensed | Same metrology core | Decide certification route (BIS vs IEC vs both) |
| IEC 62052-31:2024 Ed.2 | CONDITIONAL — product safety | Safety: insulation, clearance/creepage, abnormal operation, load-switch safety | TBD-licensed | Pad/ESD ring designed; isolation architecture undecided (shunt vs CT) | Sensor/isolation decision (D5) gates safety design; board-level |
| IEC 62053-23/24 | NO while reactive informational | Reactive accuracy classes | TBD-licensed | Q measured, freq-corrected, gain-scaled | Claiming reactive billing reopens D-28 + this row |
| IEC 62056 series | VIA IS 15959 adoption | DLMS/COSEM base standards | TBD-licensed | As IS 15959 rows | Licensed adoption text |
| Smart Meters QCO 2023, S.O.3154(E) | YES — regulatory route (verify current text) | Compulsory BIS Standard Mark Scheme-I for IS 16444 Pt1/Pt2, export exempt | n/a (procedure) | — | BIS product manual PM/IS 16444; type-test lab route |
| CEA functional/technical spec + utility tender | OWNER INPUT, not retrieved | May impose comms/prepaid/events/accuracy beyond BIS | TBD-owner | Prepaid/load-switch hooks partial | Obtain before product freeze; may decide D8/D9 |

Traceability rule for CP006+: every row gets clause number +
limit + test method copied from licensed text, mapped to a
design feature + evidence file; until then accuracy/creep/
starting/EMC/RTC claims stay BLOCKED (D-06/D-14/D-16).

## 2. ROM vs eFuse root-of-trust comparison

Current state FAIL for production (D-09/D-20): CRC32-only boot
A/B + 13 overlay payloads, keys/cal/energy in external NOR.
CRC is corruption detection, not authentication.

| Axis | Immutable boot ROM (new macro) | gf180mcu_re_efuse 32×8 (exists in open PDK) |
|---|---|---|
| Function | Stores first-stage Ed25519 verify code + pinned public-key hash; true root of trust | Stores identity/key-hash/rollback floor/lock bits (256 bit); **stores no code — cannot verify anything alone** |
| Area | 8–16 KB ROM ≈ SRAM-macro-class [estimate]; no mask-ROM macro in open PDK libs.ref — feasibility TBD, custom ROM layout likely | 222.7×365.8 µm = **0.081 mm²** (128×8: 0.170 mm², 1024 bit) [PDK data, CP004] |
| Voltage | 3.3 V native (stdcell/metal ROM) [estimate] | **5 V nominal (4.5–5.5 V) all corners vs 3.3 V die** — 5 V program/read rail + level shifting + pad/PSU decision; not drop-in |
| Qualification | ROM is logic; qual = DRC/LVS/STA like rest of die | **Unqualified**: no reliability/retention/programming-current docs in workspace; foundry enquiry required |
| Access control | Code readable is fine; key hash public | Macro reads out freely — wrapper must gate read path (key usable only by AES/CMAC engine, no CPU readback after lock); wrapper undesigned |
| Mutability / agility | Frozen at tapeout; algorithm agility nil; bug = respin | One-time programmable; per-device values; partial-blow encoding must fail safe (valid/lock bit last, parity/ECC, readback verify) |
| Anti-rollback | Version floor still needs writable monotonic store → eFuse or fail-closed sec_store (whole-flash clone rollback remains possible without eFuse floor) | Natural fit: blow-per-version floor, limited count |
| Device identity / keys | Same ROM image all devices; no per-device secret | Per-device ID + wrapped-key commitment; bulk key storage area-prohibitive — device key wrapped in NOR, unwrap key/hash in eFuse |
| RTL/freeze impact | New macro + boot FSM change = new freeze candidate | Wrapper + 5 V interface = new freeze candidate |
| Verdict | **Recommended for production root of trust** (only option that authenticates resident fw) | **CONDITIONAL complement** (identity/rollback/lock), not an alternative to ROM; 5 V + qualification are the blockers |

Bit budget check (32×8 = 256 bit): device ID 64 + key-hash/
commitment 128 (truncated) + lock/valid/parity ~16 + rollback
floors (boot + overlay slots) ~32–64 → 240–272 bit: **tight to
overflowing**; 128×8 (1024 bit, 0.170 mm²) is the comfortable
size if eFuse route is chosen [derived estimate]. Neither
decision is taken here; both are owner gates (CP004 §H.6) and
either changes RTL → sequence before freeze confirmation if
production security is in the first tapeout scope, else label
first silicon "integrity-only" explicitly.

## 3. Ed25519 memory impact + relocation options

Measured anchors: resident fw 14,718 B, imem 16,384 B, reserve
**1,666 B** (10.2%; 10% floor = 1,639 B, margin above floor
27 B). Ed25519 verify code **3–6 KB [estimate, CP004, to
measure on target build]** + ~1–2 KB stack/heap [estimate;
stack space currently 1,012 B, worst chain 800 B, margin
212 B — verify stack does not fit without RAM work].

Arithmetic: 3–6 KB into 1,666 B reserve → shortfall
**1,334–4,334 B** even consuming the entire reserve; keeping
the 10% reserve floor → must free/relocate the full
**3,000–6,000 B**. Plus OVL2 header+sig +80 B/slot flash
(13 payloads, slot size unchanged), AES-CMAC state auth
~0.3–0.6 KB imem [estimate] and eFuse wrapper ~0.5 KB
[estimate] compete for the same reserve. **Ed25519 in
resident imem as-is: FAIL.**

| Option | Quantified impact [estimates labelled] | Trust / risk |
|---|---|---|
| A. Verify in boot ROM (§2) | imem glue ~0.2–0.5 KB [est] fits reserve; ROM area SRAM-class [est]; stack in ROM stage must be budgeted | Strongest; ROM feasibility/area TBD; frozen algorithm |
| B. Grow imem 16→32 KB | +16 SRAM macros ≈ +2.7 mm² [derived: macro ~301×588 µm pitch] — exceeds free core area on 3.3×3.3 die; die grow + PnR redo | Solves space, breaks PPA/die; reject unless die decision reopened |
| C. Verify code as overlay(s) | 3–6 KB in 1,152 B window = 3–6 chunk loads [derived]; resident loader +~0.2 KB [est]; latency per load TBD-measure | **Chicken-egg**: overlay verifier itself unauthenticated unless its hash is pinned in ROM/eFuse-checked resident code; acceptable only with pinned-hash chain |
| D. Free resident space (more overlay moves / size cuts) | Must free 1.3–4.3 KB beyond reserve [derived]; 13 payloads already overlaid (632–1,116 B each); each further move adds load latency + provisioning rewrite (D-29: all 13 rewritten, base 0x4B80) | Feasible incrementally [est]; diminishing returns; stack margin 212 B still blocks verify stack |
| E. Symmetric auth instead (AES-CMAC, HW AES) | Code ~0.3–0.6 KB [est] fits reserve; per-device key in eFuse/wrapped NOR | No public-key property: factory key management + cloning risk if key extracted; overlay signing key = device key class; weaker, much cheaper |
| F. Smaller verify implementation | Verify-only optimized RV32IMC maybe 2–4 KB [est, measure first]; still > reserve alone | Measure before deciding: compile a verify-only Ed25519 for target, report exact .text/stack — bounded task, no commitment |

Recommendation: F (measure) → A (ROM) for production, E as
interim state/cal auth regardless (CMAC is right tool for
frequent records), C only with pinned hash. D-29 provisioning
rewrite (13 images) must be designed once, after the auth
format (OVL2) is frozen, to avoid rewriting twice.

## 4. Verdicts / gates

- Standards: identification PASS; clause/limit traceability
  BLOCKED on licensed purchase (owner).
- Product baseline: provisional, owner approval pending;
  Class 1 is a target, printed nowhere as a claim.
- Security production: FAIL (unchanged); plan + quantified
  options PASS as analysis. ROM-vs-eFuse + Ed25519 relocation
  = owner decision; either path changes RTL, so decide
  **before** freeze confirmation or explicitly scope first
  silicon integrity-only.
- Memory/PPA: reserve 1,666 B measured; Ed25519 shortfall
  1,334–4,334 B derived from labelled estimate; eFuse
  0.081 mm² PDK data; imem-grow +2.7 mm² derived — rejected
  on PPA. Accuracy impact: none (security/product docs only);
  creep-Q fw gate (digital doc §4) affects informational
  reactive register only.
