# Owner confirmation form — RTL freeze CP005-FREEZE-CANDIDATE-1

Status: **UNSIGNED — freeze NOT confirmed, A0 launch prohibited.**
Candidate aggregate hash:
`7ed375ae2e6b651b436ae0aad8c34db0b257fd69b939fad5a867ad1f800b166f`
(33 manifest entries verified unchanged CP006; see
`CP006_FREEZE_A0_PREP.md` §2–§4 for inventory and defect analysis.)

## Checklist (owner ticks each, or records exception)

- [ ] I confirm the candidate identity above (21 in-config RTL + 6 legacy
      RTL + 5 PnR config/constraint files; fw image not in netlist).
- [ ] Security scope decided:  [ ] ROM/eFuse before freeze (⇒ new
      candidate, do not sign yet)  /  [ ] first silicon explicitly
      "integrity-only", production security FAIL accepted for this freeze
      (D-09/D-20/D-29 remain open).
- [ ] ADC flicker disposition decided (D-30/D-01/D-31):  [ ] re-spec  /
      [ ] analog-only mitigation (no RTL change; keepout/power impact
      accepted)  /  [ ] flicker-model validation first  /  [ ]
      RTL-changing mitigation e.g. chopping (⇒ do not sign yet).
      85 dB SNDR spec is not relaxed by signing this form.
- [ ] Analog interface freeze accepted: ADC timing/clocking interfaces
      (phi1/phi2, comp clocks) unchanged by pending switch/level-shifter
      design (D-27), or exception recorded below.
- [ ] Creep-Q (D-28) decision recorded (independent of freeze):
      [ ] apply fw symmetric-gate patch + oracle update  /  [ ] keep
      accumulating, document as informational feature.
- [ ] I understand confirmation ≠ signoff: routing convergence (D-02),
      KLayout DRC (D-05), PSM (D-11), ADC qualification (D-30) and
      standards traceability (D-06) remain open; no production /
      compliance / tapeout claim follows from this freeze.
- [ ] Any future RTL/config byte change creates a new freeze candidate
      (new aggregate hash, routing re-baseline); fw-only changes do not.
- [ ] A0 budget accepted: 240 min hard wall-clock cap, stage caps and
      early-stop rules per `A0_ROUTING_EXPERIMENT_PLAN.md`
      (or amended budget written below — fixed once launched).

## Decision (owner completes exactly one)

- [ ] **CONFIRM FREEZE** of CP005-FREEZE-CANDIDATE-1 and authorize A0
      launch subject to `qualify_env.sh` PASS immediately before launch.
- [ ] **DEFER** — reason / prerequisite:
- [ ] **REJECT / NEW CANDIDATE REQUIRED** — required RTL changes:

Exceptions / amended budget / notes:

Owner: ______________________   Date (IST): ______________________

<!-- Machine check: a0_preflight_dryrun.py treats the literal line
     "OWNER DECISION: CONFIRM" in this file as recorded confirmation.
     Add that exact line only when signing CONFIRM above. -->
