# CP006 — ROM provisional security preference, memory impact,
# standards/blockers recap (2026-12-20)
Summary of CP005 `cp005_product/PRODUCT_SECURITY_MATRIX_CP005.md`.
**No security RTL written. No Ed25519 readiness claim. Production
security remains FAIL.** Decisions below are provisional
preferences pending owner approval; either path changes RTL, so
decide before freeze confirmation (D-32) or explicitly scope
first silicon "integrity-only".

## Provisional preference: immutable boot ROM as root of trust
- Current state FAIL for production (D-09/D-20): CRC32-only A/B
  boot + 13 overlay payloads, keys/cal/energy in external NOR.
  CRC is corruption detection, not authentication.
- **ROM (preferred):** stores first-stage verify code + pinned
  public-key hash; only option that authenticates resident
  firmware. 8–16 KB, SRAM-macro-class area [estimate]; no
  mask-ROM macro in open PDK libs.ref — feasibility TBD, custom
  ROM layout likely; 3.3 V native; frozen at tapeout (no
  algorithm agility, bug = respin); anti-rollback still needs a
  writable monotonic store.
- **eFuse gf180mcu_re_efuse 32×8 (conditional complement, not
  alternative):** 256 bit identity/key-hash/rollback/lock,
  0.081 mm² [PDK data]; stores no code, verifies nothing alone;
  **5 V nominal vs 3.3 V die** (rail + level shifting undecided);
  unqualified (no reliability/retention/programming docs);
  read path must be wrapper-gated (undesigned). Bit budget
  240–272 bit = tight/overflowing; 128×8 (0.170 mm²) comfortable
  [derived estimate].
- Interim regardless: AES-CMAC state auth with HW AES
  (~0.3–0.6 KB imem [estimate]) for frequent records; symmetric
  boot auth is cheaper but has no public-key property and adds
  factory key-management/cloning risk.

## Memory impact recap (measured anchors + labelled estimates)
- Resident fw 14,718 B / imem 16,384 B / reserve **1,666 B**
  (10.2%; 10% floor 1,639 B, margin above floor 27 B). Stack
  space 1,012 B, worst chain 800 B, margin 212 B.
- Ed25519 verify **3–6 KB [estimate, unmeasured on target]** +
  ~1–2 KB stack/heap [estimate] → shortfall **1,334–4,334 B**
  even consuming the whole reserve; keeping the 10% floor means
  freeing/relocating the full 3,000–6,000 B. Verify stack does
  not fit the 212 B margin. **Ed25519 in resident imem as-is:
  FAIL; readiness NOT claimed.**
- Options (CP005 §3): A verify-in-ROM (imem glue ~0.2–0.5 KB
  [est], strongest, ROM feasibility TBD) — preferred for
  production; B imem 16→32 KB (+~2.7 mm² derived, breaks
  3.3×3.3 die/PPA — rejected unless die reopened); C overlay
  verifier (chicken-egg, only with pinned-hash chain); D free
  resident space (1.3–4.3 KB more, diminishing returns);
  E AES-CMAC symmetric (fits, weaker); F measure a verify-only
  RV32IMC build first (maybe 2–4 KB [est]) — bounded next step,
  no commitment. Sequence F → A, E interim.
- Also competing for reserve: OVL2 header+sig +80 B/slot flash
  (13 payloads), eFuse wrapper ~0.5 KB [estimate]. D-29
  provisioning rewrite (13 images, base 0x4B80) must be designed
  once, after the auth format is frozen.

## Standards / blockers recap
- Identified (CP004/CP005): IS 16444 Pt1:2015 (primary,
  direct-connected Class 1 target — target, not claim),
  IS 15959 Pt1/Pt2 (DLMS/COSEM), IS 13779:2020 referenced,
  IEC 62052-31:2024 safety conditional, IEC 62052-11/62053-21
  conditional export route, Smart Meters QCO 2023 BIS route.
  **Every numeric limit TBD-licensed-text; none invented.**
  Clause-level traceability BLOCKED on licensed purchase (D-06,
  owner). CEA/utility tender input still owner-supplied.
- Open blockers carried into CP006: D-05 KLayout DRC (prep in
  CP006_KLAYOUT_SECURITY_PREP.md, install approval-gated);
  D-06 standards limits; D-09/D-20/D-29 security/provisioning;
  D-32 freeze confirmation (ROM/eFuse scope first); D-02/D-25
  routing (259 @ iter4 historical, 231 UNVERIFIED); ADC flicker
  D-30 + supply-noise D-31; creep-Q patch D-28 proposed not
  applied. R-EN 0.454% vs proposed unconfirmed 0.5% inherited,
  not re-verified CP005; no compliance claim anywhere.
