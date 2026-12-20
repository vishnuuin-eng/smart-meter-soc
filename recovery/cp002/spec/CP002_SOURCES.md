# CP002-02 evidence / sources (2026-12-20)

Rule: only official BIS/IEC scope/edition text is cited for standards;
no numeric limit is taken from previews, secondary summaries, or memory.
Archive.org/Scribd full texts found in search were **not** used (not a
legitimate licensed source for clause values).

## Official standards sources (accessed 2026-12-20)
- BIS e-Sale preview, IS 16444 Part 1:2015 (reaffirmed 2020), cl.1 Scope
  + cl.2 References only:
  https://standardsbis.bsbedge.com/BIS_Preview.aspx?id=16444_2015_Reff2020
- BIS e-Sale preview, IS 16444 Part 2:2017, cl.1 Scope:
  https://standardsbis.bsbedge.com/BIS_Preview.aspx?id=16444_2
- BIS IS details, IS 16444:2015 (amendments count, ETD 13):
  https://www.services.bis.gov.in/php/BIS_2.0/bisconnect/standard_review/Standard_review/Isdetails?ID=MjIwNTY%3D
- BIS programme of work ETD 13 (16444 Pt1 reaffirmed Aug 2020, 4
  amendments; Pt2:2017, 1 amendment; 15959 Pt2:2016 amendment entries):
  https://www.services.bis.gov.in/php/BIS_2.0/bisconnect/pow_details?tecd=65&tc=247
- BIS IS details, IS 15959:2011 Part 1 (Amendment No.6, referenced
  IS/IEC 62056 parts):
  https://www.services.bis.gov.in/php/BIS_2.0/bisconnect/standard_review/Standard_review/Isdetails?ID=MjEyMjk%3D
- IEC webstore, IEC 62053-21:2020 Ed.2.0 (scope, CHF 115, stability 2027):
  https://webstore.iec.ch/en/publication/28660
- IEC webstore, IEC 62052-11:2020 Ed.2.0 (scope, CHF 405):
  https://webstore.iec.ch/en/publication/28212
- IEC 62053-21:2020 preview ToC only (Tables 1–4 exist; values absent):
  https://cdn.standards.iteh.ai/samples/23377/def61e0e073642a9adbb28e18c9d5077/IEC-62053-21-2020.pdf

## Manufacturer literature (sensor/cal context only, not requirements)
- Analog Devices, Current Sensing for Energy Metering (shunt inductance
  phase, CT phase 0.1–0.3°, tanφ error):
  https://www.analog.com/media/en/technical-documentation/tech-articles/current-sensing-for-energy-metering.pdf
- Analog Devices AN-1259 (gain/phase/offset cal stages; shunt phase):
  https://www.analog.com/en/resources/app-notes/an-1259.html

## Secondary, flagged unverified in report (not relied on for limits)
- BIS QCO 2023 / Amendment 4 claims (consultant site); CEA Feb-2020 tech
  spec via Scribd; utility tender spec via GeM. All TBD-verify primary.

## Repo evidence used (paths relative to project/meter/)
recovery/RECOVERY_CHECKPOINT_001.md; recovery/m1/M1_ENERGY_GAPS.md,
M1_CANDIDATES.md, M1_DECISION_MATRIX.md; recovery/parallel/
M6_TRACEABILITY.md; adc/ADC_SPEC.md, OPTION_A_ENERGY_STUDY.md (5ba),
OPTION_A_PART2.md (5bb), BANDGAP_LP_RESULTS.md (5w), AFE3_RESULTS.md
(5ap), DROOP_RESULTS.md (5au); fw/CAL_RESULTS.md (5bc);
rtl/metrology_v4.v, rtl/chip_top.v, rtl/meter_post_serial.v;
fw/dlms_model.c/.h, fw/main.c, fw/sec_store.h. No sims rerun.
