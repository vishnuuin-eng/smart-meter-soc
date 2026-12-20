# CP002-02 traceability matrix update (delta to recovery/parallel/M6_TRACEABILITY.md)

Rules unchanged: no regulatory limit stated; every limit cell stays
TBD-verify-from-standard until filled from licensed text (edition+clause).
This file updates edition/applicability/evidence/gap columns only.
Report: CP002_SPEC_OPTIONA_REPORT.md; sources: CP002_SOURCES.md.

| ID | Standard edition/applicability (CP002) | Evidence/gap update (CP002) |
|---|---|---|
| TR-01 Active energy | IS 16444 Pt1:2015 reaff.2020 + amendments (BIS preview cl.1: class1/2, direct-connected, load switch, comms) is primary candidate IF product matches; IEC 62053-21:2020 Tables 3–4 exist, values BLOCKED | Budget updated 0.454% worst-case conditional (supply/clock/cal rows added); sensor rows converted to procurement spec; cal persistence unwired = gate |
| TR-02 Reactive/apparent | IS 16444 Pt1 is watthour (active); var-hour is Pt2 transformer-operated class 0.2S/0.5S/1.0S — reactive claim basis TBD; IEC 62053-23/24 TBD | Q not gain-scaled in firmware (code); Q freq correction done 5bc |
| TR-03 Starting/creep | IEC 62053-21:2020 Tables 1–2 exist, values BLOCKED | NEW: creep threshold=0 disabled in fw/main.c; residual 0.013 W would register; policy decision required |
| TR-04 Influence quantities | IEC 62052-11:2020 general/EMC/climatic + 62053-21 Table 4; IS limits BLOCKED | Supply sensitivity quantified 0.28%/100 mV shared-ref; PSU spec derived ±~11 mV for ≤0.03% row; temp range itself TBD |
| TR-05 ADC SNDR internal | Internal only; no SNDR requirement in official scope text found — absence not proof, clause check BLOCKED | FAIL stands 4.9%; amplitude <0.1% wording conflicts with 1.6% droop residual @2.45 kHz — reword at owner gate |
| TR-06 Anti-tamper | IEC 62052/62053 scope explicitly excludes tamper measures; IS 16444/15959 tamper clauses BLOCKED | Neutral channel exists; event log still missing (M6) |
| TR-07 Load/billing profile | IS 15959 Pt1:2011 Amend.6 / Pt2:2016+amendments (BIS) | NEW DEFECT: energy accumulator overflow ≈1.28 kWh (fw/dlms_model.c energy_add) — must-fix + long-run test |
| TR-08 DLMS/COSEM | IS 15959 Pt1/Pt2 companion specs over IS/IEC 62056 (BIS details) | Unchanged from M6; conformance TBD |
| TR-09 Security | IS 15959 clauses BLOCKED | sec_store has no cal fields — extend provisioning record for gain/phase |
| TR-10 Clock/RTC | IEC 62052-11:2020 adds time-keeping accuracy (value BLOCKED) | Clock ppm → energy ppm directly (analytic); crystal/PLL unselected; 50 ppm allocation derived |
| TR-11 Display | IS 16444 Pt1 scope includes display; content BLOCKED | Unchanged |
| TR-12 Relay/load switch | IS 16444 Pt1 excludes meters without internal load switch — applicability forces product decision | Relay driver exists; switch rating/safety TBD |
| TR-13 Comms interfaces | IS 16444 Pt1: built-in or plug-in bidirectional module; IS 15959 profile BLOCKED | Physical layer still open (M6) |
| TR-14 Power/burden/supply | Limits BLOCKED | AFE 4.77 mW tt measured; PSU regulation/ripple now a derived requirement (§2.3 report) |
| TR-15 Insulation/EMC/ESD | IEC 62052-11:2020 EMC/climatic, safety in 62052-31:2015; levels BLOCKED | Unchanged: no test evidence |
| TR-16 Mech/environmental | IS 16444 Pt1 indoor/outdoor; ranges BLOCKED | −10..60 °C is internal assumption only |
| TR-17 FW integrity | IS 15959 security BLOCKED | Unchanged (CRC32 only) |
| TR-18 Calibration persistence | Internal + type-approval TBD | Gain hardcoded 1.0, phase default-only, neither persisted — quantified consequence +0.604% PF0.5 example; closure defined |
| TR-19 Mfg test/BIS type test | QCO/certification route TBD-verify primary (secondary claim only) | Unchanged: no test strategy |
| TR-20 PD signoff | Internal gate | Unchanged from M6 (DRT/LVS open) |

New rows proposed:
| TR-21 | Sensor procurement spec (gain drift ≤0.10%, phase residual ≤0.02° over I/T) | Sensor+divider | Internal derived | A,T,X | Report §2.1 | Part selection BLOCKED on product definition |
| TR-22 | Long-duration accumulation integrity (overflow, register persistence, creep policy) | FW | Internal; creep limit TBD-verify | T | Report §2.9 analytic defect | Fix + accelerated long-run test |
| TR-23 | Power-up/settling behaviour (discarded window, first-window accuracy) | FW+metrology | TBD-verify-from-standard | A,T | Report §2.6 analytic | Spec decision + test |
