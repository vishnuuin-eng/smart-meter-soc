# Independent security review gate — Mission 068R slice 3

Date: 2026-12-25. **This document defines the gate. It is not a review
and contains no verdict.** Current known state: production security
**FAIL** on the items in §3 (CP005/CP007 carry-over). No production
until this gate passes per §5.

## 1. Independence and scope rules

- Reviewer must be independent of the design authors and of the agent
  that produced the design evidence (external reviewer, lab, or a
  separately-tasked audit agent with no authorship of the blocks under
  review — owner appoints and records who/why independent).
- Scope is the production-intent configuration only: frozen RTL/FW
  build, frozen security architecture (ROM/eFuse/key management),
  provisioning process, and meter-level interfaces. Engineering-sample
  configurations must be labelled and reviewed separately if claimed.
- Reviewer gets source + evidence pack (§4), not summaries alone.
  Findings are severity-rated by the reviewer; the design team does not
  downgrade its own findings.
- Licensed-profile conformance (IS 15959 Pt1/Pt2 security clauses) can
  only be reviewed once licensed texts are procured (Gate G1); until
  then review is against the owner-approved security requirements
  statement, and the report must state that limitation.

## 2. Threat areas in scope

| # | Threat area | Questions the review must answer |
|---|---|---|
| S1 | Boot / overlay / firmware-upgrade authenticity | Can forged, modified, or rolled-back boot/overlay/FW images execute? Is CRC32 anywhere still load-bearing for trust? Is the verifier itself authenticated (no chicken-egg overlay verifier)? |
| S2 | Key storage and provisioning | Are DLMS enc/auth keys, LLS password, DRBG seed, cal and energy state readable from external NOR? Wrapped/committed how? Key injection, per-device uniqueness, factory handling, zeroize, key change/rotation? |
| S3 | Fail-closed behaviour | Absent, blank, corrupt, torn-write, and unprovisioned flash; association gating; any legacy-public or no-auth path reachable in production build? |
| S4 | DLMS association and authorization | Mechanism 0/1/5 handling, HLS-GMAC challenge freshness (TRNG/DRBG), invocation-counter persistence and (key,IV) reuse after reset/rollback, role matrix per object/method, glo-SET/SET-with-list gaps |
| S5 | Crypto implementation | AES-GCM tag verification before plaintext release, constant-time compares, HW AES key readback/zeroize, side-channel and fault-injection exposure proportionate to meter threat model |
| S6 | TRNG / entropy | RO entropy health tests, fallback behaviour, silicon characterisation plan; no entropy claim beyond evidence |
| S7 | POR / bias_valid / brownout | No conversion, relay actuation, key use, or counter advance before bias_valid; dip/interruption safe-state; POR42 evidence |
| S8 | DFT / test / debug | Scan, test modes, debug UART, manufacturing test exit — interlocked with production lock? Can test access extract keys or bypass auth? |
| S9 | Tamper and physical | Neutral/phase tamper logic, enclosure/seal assumptions, magnetic/DC tamper at meter level, flash chip-off readout assumption stated explicitly |
| S10 | Audit and events | Authorization/audit log integrity, event-log completeness vs licensed/tender set, log rollback/truncation |
| S11 | Supply chain / build integrity | Reproducible FW build, image signing-key custody, overlay provisioning rewrite (all payloads) under frozen auth format, version/rollback floors |
| S12 | Denial of service / safety interaction | Malformed HDLC/APDU robustness, relay connect/disconnect abuse, load-switch safety interlocks |

## 3. Known FAILs the review must disposition (not rediscover)

1. CRC32-only boot A/B + overlay authentication (`fw/BOOT_RESULTS.md`,
   `fw/OVERLAY_RESULTS.md`); Ed25519 verify blocked on imem reserve
   (3–6 KB estimate vs 1,666 B reserve, CP005 §3) pending ROM decision.
2. Plaintext keys/state in external NOR (`fw/SEC_STORE_RESULTS.md`).
3. Legacy-public fallback reachable in some configurations
   (`fw/SET_RESULTS.md`); absent-flash fail-closed to re-prove.
4. Authz/audit firmware size vs reserve — FAIL as last measured;
   re-measure on frozen build.
5. POR/bias_valid absent in FW/RTL as last recorded; POR42 reserved.
6. DFT interlock: no design evidence yet.

Each must end as: fixed + regression evidence, or removed from
production claim by explicit owner decision recorded in the report.
"Accepted risk" requires owner signature per finding, not a blanket waiver.

## 4. Evidence pack checklist (assemble before review starts)

- [ ] Frozen RTL/FW identifiers: commit hashes, build scripts, size
      report with reserve margin, overlay image manifest
- [ ] Security architecture document: root of trust, ROM/eFuse decision,
      key hierarchy, provisioning, rollback floors, lock states
- [ ] Threat model: assets, attacker access (optical port, comms,
      flash chip-off, enclosure opening), assumptions stated
- [ ] Source: boot loader, overlay loader, sec_store, DLMS
      association/crypto, AES/TRNG RTL, relay/POR logic, DFT controls
- [ ] Test evidence: negative tests for S1–S4 (forged image, corrupt/
      absent flash, replayed HLS, IC rollback), fuzz/malformed-frame results
- [ ] POR42 report (once executed) and bias_valid design evidence
- [ ] Manufacturing/provisioning process: key injection, cal, test exit,
      signing-key custody
- [ ] Licensed IS 15959 Pt1/Pt2 security-clause traceability (Gate G1)
      or explicit statement it is unavailable and review is limited
- [ ] Known-FAIL disposition list (§3) with fix commits or owner decisions
- [ ] Previous findings and re-review status, if any

Review does not start (clock does not run) until the pack is complete
or gaps are listed as findings by default.

## 5. Pass-criteria process

1. Reviewer issues findings with severity (critical/high/medium/low),
   affected asset, and reproduction or code reference.
2. **Pass requires:** zero open critical/high findings; medium findings
   fixed or owner-risk-accepted in writing per finding; §3 items all
   dispositioned; evidence pack complete for the exact frozen build
   reviewed (any RTL/FW/security change after review reopens affected
   areas for re-review).
3. Re-review of fixes by the same independent reviewer (delta review
   acceptable if scope of change is bounded and stated).
4. Final report signed by reviewer + owner acceptance recorded;
   report states limitations (e.g. no silicon, no licensed profile,
   no side-channel lab testing) — limitations bound the claim.
5. Gate G3 in `SUMMARY.md` closes only on that signed report.
   A checkpoint CONDITIONAL_PASS, internal audit, or this document
   never closes it.

## 6. Explicit non-claims until gate passes

No "secure boot", "advanced security profile", "tamper-proof", or
firmware-upgrade authenticity claim in any datasheet, tender response,
or BIS submission. Interim wording, if needed: "security architecture
under independent review; production security not yet qualified."
