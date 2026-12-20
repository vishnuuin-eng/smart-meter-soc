# CP007 — Indian metering standards requirements matrix (2026-12-20)

Product baseline (provisional, owner approval pending, carried from
CP005/CP006): single-phase direct-connected GF180MCU smart-meter SoC,
**Class 1 target (not a claim)**, 230 V / 50 Hz / 10(60) A to evaluate,
active-energy billing, reactive informational, DLMS/COSEM, internal
load-switch interface. This is a chip/SoC project; most standards below
apply to the finished meter, so SoC relevance is via the meter-level
requirements the silicon + firmware must enable.

**Hard rule honoured throughout: no numeric limit is asserted from
memory, secondary summaries, or search snippets.** Every accuracy,
starting-current, creep, EMC, insulation, climatic, RTC, load-switch
and power-consumption limit is `TBD-licensed-text` until copied from a
licensed copy. Numbers that do appear are either (a) the owner's
provisional product target above, (b) scope boundaries quoted from an
accessible authoritative preview (labelled as scope, not a design
limit), (c) procedural facts from the BIS Product Manual, or
(d) inherited CP005/CP006 design evidence (labelled inherited, not
re-verified in CP007). Unofficial full-text copies of BIS standards
found in search results were **not** used as a source for limits or
clause text: they are not the licensed edition, may predate
amendments, and using them would defeat the traceability purpose.

Security carry-over (CP006, unchanged): immutable boot ROM is the
provisional root-of-trust preference; eFuse is a conditional complement
only. **Ed25519 verify remains BLOCKED** pending memory/security
decisions: 3–6 KB estimate vs 1,666 B imem reserve (shortfall
1,334–4,334 B), verify stack does not fit the 212 B margin, production
security FAIL. No security RTL, no readiness claim. This interacts with
IS 15959 Pt 2 advanced-security / firmware-upgrade rows below.

## 1. Sources used, access status, authority

All accessed 2026-12-20. "Accessible" = authoritative text/preview read
without payment. "Paywalled" = only catalogue/preview/scope visible;
full text requires licensed purchase. Secondary sources are flagged
and never used for limits.

| # | Source | URL (verbatim) | Access | Authority / use |
|---|---|---|---|---|
| S1 | BIS e-Sale preview, IS 16444 Pt 1:2015 (Reaff. 2020), Cl. 1–2 | https://standardsbis.bsbedge.com/BIS_Preview.aspx?id=16444_2015_Reff2020 | Accessible preview (scope+references only); full text paywalled | Primary: scope Cl. 1.1–1.4, normative references Cl. 2 |
| S2 | BIS e-Sale preview, IS 15959 Pt 2:2016 (Reaff. 2021), Cl. 1 | https://standardsbis.bsbedge.com/BIS_Preview.aspx?id=15959_2_2016_AMD2_Reff2021 | Accessible preview (scope only); full text paywalled | Primary: scope Cl. 1.1–1.3 feature list |
| S3 | BIS ETD 13 Programme of Work (published standards, amendments, drafts) | https://www.services.bis.gov.in/php/BIS_2.0/bisconnect/pow_details?tecd=65&tc=247 | Accessible | Primary: current editions/amendment counts for IS 13779:2020, IS 15884:2024, IS 15959 Pt1/2/3, IS 16444 Pt1/2, IS/IEC 62056 adoptions; draft amendment status |
| S4 | BIS Product Manual PM/IS 16444 (Part 1)/6, October 2026 | https://bmqsdqljvwgm.compat.objectstorage.ap-mumbai-1.oraclecloud.com/BisProd/bisProd/Standard_Review/Standard_Product_Manual/2026/10/734_1791973154.pdf | Accessible PDF | Primary for certification procedure + clause map (which IS 16444 clause invokes which IS 13779/15884/15959 clause); contains no limits |
| S5 | BIS e-Sale preview, IS 15884:2024, Cl. 1 | https://standardsbis.bsbedge.com/BIS_Preview.aspx?id=15884_2024 | Accessible preview (scope only); full text paywalled | Primary: prepayment-meter scope, switch utilisation categories named |
| S6 | IEC Webstore, IEC 62052-11:2020 (Ed. 2.0) | https://webstore.iec.ch/en/publication/28212 | Accessible catalogue/scope; full text paywalled | Primary: edition, scope summary, safety moved to IEC 62052-31 |
| S7 | IEC Webstore, IEC 62053-21:2020 (Ed. 2.0) | https://webstore.iec.ch/en/publication/28660 | Accessible catalogue/scope; full text paywalled | Primary: classes 0,5/1/2 active-energy scope |
| S8 | IEC Webstore, IEC 62052-31:2024 (Ed. 2.0) | https://webstore.iec.ch/en/publication/64932 | Accessible catalogue/scope; full text paywalled | Primary: product-safety scope, replaces 2015 Ed. 1 |
| S9 | IEC Webstore, IEC 62053-23:2020 (withdrawn) | https://webstore.iec.ch/en/publication/29239 | Accessible catalogue | Primary: reactive classes 2/3; withdrawal date shown 2026-11-06, "should not be used for new meter designs" per catalogue text |
| S10 | Smart Meters (Quality Control) Order, 2023, S.O. 3154(E) — Gazette text via tracker | https://gazettetracker.com/g/CG-DL-E-17072023-247365 | Accessible (Gazette reproduction); verify against egazette before legal reliance | Regulatory: compulsory BIS Standard Mark, Scheme-I, IS 16444 Pt1/Pt2, export exemption |
| S11 | CEA (Installation and Operation of Meters) Amendment Regulations, 2026, Gazette 1 Apr 2026 — via tracker | https://gazettetracker.com/g/CG-DL-E-01042026-271483 | Accessible (Gazette reproduction); verify against egazette/CEA before legal reliance | Regulatory: Reg. 4(1)(b) substituted — smart meters conforming to relevant IS where communication network exists; AMI prepayment functionality + interoperability |
| S12 | CEA draft Amendment Regulations 2026 invitation (official CEA PDF, pre-final) | https://cea.nic.in/whats-new/file?path=/home/cea_website/reports/general/en/Invitation_of_public_comment_on_Draft_Central_Electricity_Authority_Installation_and_Operation_of_Meters_Amendment_Regulations_2026_last_date_of_submission___26.03.2026.pdf&mode=view | Accessible | Primary (draft stage): confirms Reg. 4(1)(b) wording lineage; superseded by S11 for final text |
| S13 | Ministry of Power parliamentary answer 22.07.2024 (RDSS SBD, CEA AMI functional requirements Aug 2016, cyber security) | https://www.powermin.gov.in/static/uploads/2025/08/40b94e3a00fa2590f6c7b60de6e63886.pdf | Accessible | Primary (official statement): RDSS AMI Standard Bidding Document exists, incorporates MeitY/CERT cyber-security practices; IS 16444 → IS 15959 DLMS/COSEM |
| S14 | Ministry of Power parliamentary answer 25.11.2024 (RDSS scale, IS 15959 Pt 2 data exchange, MDM interfaces) | https://www.powermin.gov.in/static/uploads/2025/08/3752516e7c31ffedc333fd7ad68cc2d5.pdf | Accessible | Primary (official statement): model SBD for smart prepaid metering; MDM interface standards named |
| S15 | REC guidance note, Model SBD for AMISP smart system metering (DBFOOT) | https://prod.recl.co.in/uploads/files/Guidance-NoteAMISP-System-Metering-SBDv113072022.pdf | Accessible | Scheme/procurement: SBD structure; project-specific values are in each DISCOM RFP, not in the model |
| S16 | CPRI Energy Meter Testing Laboratory scope | https://www.cpri.res.in/en/node/1621 | Accessible | Verification route: type testing + DLMS protocol testing to IS 16444 / IS 15959 Pt1–3 |
| S17 | BIS IS-details page, IS 16444 (Part 1):2015 | https://www.services.bis.gov.in/php/BIS_2.0/bisconnect/standard_review/Standard_review/Isdetails?ID=MjIwNTY%3D | Accessible | Primary: 4 amendments; referenced IS/IEC list as originally published |
| — | Secondary explainers (consultant/vendor/lab blogs) found in search | not cited for requirements | Accessible | Used only as leads (e.g. Amdt 4 transition dates); every such fact below is flagged "verify" |

Edition-chain warning (important, from S3+S4+S17): IS 16444 Pt 1:2015
as published referenced IS 13779:1999, IS 15884:2010 and
IS 15959 Pt 2:2011-draft-era text. The October 2026 Product Manual
(S4) instead maps tests to **IS 13779:2020** and **IS 15884:2024**
clauses, and S3 lists IS 16444 Pt 1 with **4 amendments** (Amdt 4
established 2026; a secondary source gives transition to
16 Feb 2027 — verify in BIS Gazette notification at procurement).
Which edition chain legally applies at type-test date must be
confirmed from the licensed amended text + BIS notification, not
assumed. Likewise S3 shows a draft Amendment 1 to IS 13779:2020 in
wide-circulation stage — not yet a requirement.

## 2. Requirements matrix

Evidence status key: `BLOCKED-licensed` = cannot close without licensed
text; `INHERITED` = CP005/CP006 evidence, not re-verified CP007;
`NONE` = no design evidence yet; `N/A` = not applicable to provisional
product. Verification = how compliance would eventually be shown
(meter-level type/routine/acceptance test per S1 Cl. 1.1, protocol test
per S2 Cl. 1.2, BIS Scheme-I per S4/S10) — the SoC alone cannot be
"certified" to these meter standards.

| ID | Standard / clause (accessible level) | Applies? | Requirement topic | Limit | Verification method | Evidence status | Gap / next action |
|---|---|---|---|---|---|---|---|
| R1 | IS 16444 Pt1:2015+Amdt1–4, Cl. 1.1 (S1) | YES — primary | Static watthour smart meter, Class 1/2, 50 Hz, single/three-phase; type, routine & acceptance tests | TBD-licensed | BIS Scheme-I type test (S4: sample qty 3), routine/acceptance per licensed text | BLOCKED-licensed; Class 1 is target only | Procure licensed text incl. Amdt 4; confirm transition date |
| R2 | IS 16444 Pt1 Cl. 1.2–1.4 (S1) | YES | Meter = measuring element(s) + ToU register(s) + display + **load switch** + built-in or plug-in bi-directional comms module; indoor/outdoor; import or import+export; excludes >600 V terminals (scope boundary), external-CT, portable, no-load-switch meters | Scope only | Design review vs licensed architecture clauses; type test | INHERITED: relay interface RTL, DLMS stack; comms physical layer undecided | Decide comms module type (built-in/plug-in/CPCM) + WAN/NAN technology (S4 licence-scope fields); export/net-metering decision |
| R3 | IS 16444 Pt1 Cl. 6.1 metering → IS 13779 Cl. 4, 5.1–5.4 (S4 map) | YES | Metering requirements (quantities, registers) | TBD-licensed | Type test; design traceability | INHERITED: energy/Vrms/Irms/freq/Q registers, load profile | Licensed clause text; register/ToU completeness check |
| R4 | IS 16444 Pt1 Cl. 6.2/6.3 construction, clearance & creepage → IS 13779 Cl. 6.1–6.4, 6.6 (S4) | YES (meter/board) | General construction, clearance/creepage | TBD-licensed | Inspection/measurement, type test | NONE at meter level; SoC pad/ESD ring only (INHERITED) | Board/enclosure design; sensor/isolation decision gates this |
| R5 | IS 16444 Pt1 Cl. 6.4 heat/fire, 6.5 mechanical, 6.9 climatic → IS 13779 Cl. 6.8; 12.3.1–12.3.3, 6.9/12.5, 8/12.6 (S4) | YES (meter) | Resistance to heat/fire; shock/vibration/spring-hammer; dust/water penetration; climatic influence | TBD-licensed | Type test at BIS-recognised lab (e.g. CPRI, S16) | NONE | Enclosure/materials; SoC operating-range spec must be derived once limits known |
| R6 | IS 16444 Pt1 Cl. 6.6/10.3 display; 6.7 output device → IS 13779 Cl. 6.10/6.11 (S4) | YES | Display of values; output device (pulse/test output topic) | TBD-licensed | Inspection + functional test; S4 notes manufacturer certificate for electronic display per Cl. 6.6 | INHERITED: LCD peripheral RTL | Display parameter list vs licensed text |
| R7 | IS 16444 Pt1 Cl. 6.8 marking (S4) | YES (meter) | Packing/marking + Standard Mark | Procedural | BIS licence inspection | NONE | Only relevant at productisation; licence scope fields in S4 §6 define rating declarations (Ib/Imax etc.) |
| R8 | IS 16444 Pt1 Cl. 6.10 electrical: 6.10.1 power consumption; 6.10.2 supply-voltage influence → IS 15884 Cl. 4.4.2; 6.10.3 short-time overcurrent → 4.4.3; 6.10.4 self-heating → 4.4.4; 6.10.5 heating → 4.4.5 (S4) | YES | Power consumption; voltage dips/interruption behaviour; overcurrent; heating | TBD-licensed | Type test (S4 Annex B equipment list) | INHERITED partial: AFE power measured at chip level only; no meter-level consumption | Meter PSU + comms-module consumption budget once limit known; comms choice strongly affects this |
| R9 | IS 16444 Pt1 Cl. 6.10.6 insulation → IS 13779 Cl. 12.7.6.x (HV, insulation resistance), 9.5 (impulse) (S4) | YES (meter/board) | Insulation, impulse voltage, earth-fault immunity topic | TBD-licensed | Type + routine test (S4: insulation resistance each meter) | NONE | Isolation architecture (shunt vs CT) decision; board creepage/insulation design |
| R10 | IS 16444 Pt1 Cl. 6.11 EMC → IS 15884 Cl. 4.5, 5.5 (incl. 5.5.2 ESD, 5.5.3 HF field, 5.5.5 radio interference per S4 Annex A) | YES | EMC immunity/emission | TBD-licensed | Type test; retest subset on comms-module change (S4 Annex A.3) | NONE | Board-level EMC design; RF module choice; no chip-level claim possible |
| R11 | IS 16444 Pt1 Cl. 6.12 accuracy → IS 13779 Cl. 11.1 (error vs current), 11.2 (influence quantities), 11.3 (temperature), 11.4 (no-load/creep), 11.5 (starting), 11.6 (meter constant), 11.7 (repeatability) (S4) | YES — core SoC relevance | Accuracy class error limits and influence-quantity behaviour | TBD-licensed | Type test on reference bench; pre-compliance error budget vs licensed tables | INHERITED: internal R-EN budget vs proposed unconfirmed internal target; creep flag/threshold unconfirmed; **no compliance claim** | Licensed error tables are the single highest-value procurement item; then re-baseline error budget (sensor phase/gain, bandgap TC dominate per CP005) |
| R12 | IS 16444 Pt1 Cl. 7 + 10.4 load switch → IS 15884 Cl. 4.8.2; utilisation categories UC1/UC2/UC3 (S4, S5) | YES | Load connect/disconnect switching capability & test | TBD-licensed | Switching type test (S4 grouping by UC) | INHERITED: relay interface RTL only | Choose UC category + relay/switch component; firmware connect/disconnect logic vs Cl. 11 functional rules |
| R13 | IS 16444 Pt1 Cl. 8 + 10.5 data exchange → IS 15959 Pt1 + Pt2; Cl. 11 of IS 15959 Pt2 protocol test (S4) | YES | DLMS/COSEM data exchange | TBD-licensed (object/attribute tables) | DLMS protocol testing (CPRI, S16); S4: periodic retest from BIS-recognised lab | INHERITED: HDLC+GET, association, profile/block/SET paths tested host-side | Licensed object model; conformance gap analysis |
| R14 | IS 16444 Pt1 Cl. 9 communicability, 9.2 RF technology, 10.6 communicability test (S4) | YES if RF/NAN chosen | Communication technology requirements (WAN IPv6 / NAN PLC/RF per S4 licence scope) | TBD-licensed | Communicability test with HES/DCU (S4 Annex B) | NONE — comms undecided | Owner decision: cellular WAN vs RF/PLC NAN vs plug-in CPCM; drives antenna, power, EMC, cost |
| R15 | IS 16444 Pt1 Cl. 11 functional requirements (S4) | YES | Smart-meter functions (events, tamper, load control, prepayment-related behaviour topics) | TBD-licensed | Functional test with HES (S4) | INHERITED partial: tamper compare, event counters, load profile | Licensed functional clause; prepaid-in-meter vs prepaid-at-HES/MDM decision (see R24/R25) |
| R16 | IS 16444 Pt1 Annex A CPCM (S4 Annex A.4) | CONDITIONAL | Common pluggable communication module compliance | TBD-licensed | Per licensed annex | NONE | Only if CPCM route chosen in R14 |
| R17 | IS 15959 Pt1:2011+Amdt1–6 (S3; scope via S2/S16) | YES | Companion specification, static energy meter: COSEM object model, OBIS, associations, security, data exchange as companion to IS/IEC 62056 series | TBD-licensed | DLMS protocol test | INHERITED as R13; keys in external NOR (CP005 D-20) | Licensed text; security-suite/key-management design vs ROM preference |
| R18 | IS 15959 Pt2:2016+Amdt1–3, Cl. 1.1–1.3 (S2) | YES — smart meter | Used with Pt1 for direct-connected meters per IS 16444; COSEM objects/interface classes/instances/attributes/methods, event & status tables, DLMS services, communication profile; protocol & communication testing (Cl. 1.2); shall support: (a) association, (b) in-home display, (c) push, (d) **advanced security profile**, (e) communication profile, (f) **firmware upgrade**, (g) connect/disconnect, (h) parameter list | TBD-licensed | Protocol/communication testing per Cl. 1.2 / Cl. 11 (S4) | INHERITED partial; **firmware-upgrade authenticity BLOCKED** (Ed25519/memory, CP006); push/IHD not evidenced | Licensed profile; map each Cl. 1.3 feature to firmware evidence or gap; security architecture decision gates (d)+(f) |
| R19 | IS 13779:2020 (S3) + draft Amdt 1 in WC stage (S3) | YES — referenced | a.c. static watthour meters Class 1/2: construction, accuracy (Cl. 11), tests (Cl. 12) as invoked by R3–R11 | TBD-licensed | As R3–R11 | BLOCKED-licensed | Procure 2020 edition (not 1999); monitor draft Amdt 1 |
| R20 | IS 15884:2024 (S3, S5) | YES — referenced; prepayment functions CONDITIONAL | Direct-connected static prepayment meters Class 1/2; invoked for EMC/electrical/load-switch clauses; S4 Note-1: prepayment-function requirements apply only for standalone prepayment meters (prepayment in meter) | TBD-licensed | As R8/R10/R12 | BLOCKED-licensed | Procure 2024 edition (supersedes 2010); decide prepaid architecture |
| R21 | IS 16444 Pt2:2017+Amdt1 / IS 15959 Pt3:2017+Amdt1 (S3) | NO | Transformer-operated Class 0.2S/0.5S/1.0S smart meters | — | — | N/A | Revisit only if transformer-operated variant approved; internal CT sensor ≠ transformer-operated product |
| R22 | IS/IEC 62056 adoptions: 62056-21, -42, -46 (HDLC), -4-7 (IP transport), -5-3 (application layer), -6-1 (OBIS), -6-2 (interface classes) (S3) | YES via IS 15959 | DLMS/COSEM base suite | TBD-licensed | Protocol test | INHERITED partial (HDLC path) | Procure only parts actually implemented; confirm which transport (HDLC vs IP) product will claim |
| R23 | IEC 62052-11:2020 / IEC 62053-21:2020 / IEC 62052-31:2024 (S6–S8) | CONDITIONAL — IEC/export or utility-spec route | General requirements/tests/EMC/climatic (62052-11); Class 0,5/1/2 active-energy accuracy (62053-21); product safety (62052-31 Ed.2, replaces 2015) | TBD-licensed | IEC type test / CB-style route if chosen | NONE | Owner decision: BIS-only vs BIS+IEC; safety design (R4/R9) should anticipate 62052-31 even if BIS-first |
| R24 | IEC 62053-23:2020 reactive (S9); IEC 62052-41:2022 multi-rate registration | NO / CONDITIONAL | Reactive accuracy classes 2/3 — **withdrawn 2026-11-06, not for new designs** (S9); multi-energy/multi-rate registration methods | TBD-licensed | — | INHERITED: Q informational only | Do not design to 62053-23; if reactive billing ever claimed, identify successor standard first. 62052-41 only if ToU/multi-rate registration claimed beyond IS text |
| R25 | Smart Meters (Quality Control) Order, 2023, S.O. 3154(E) (S10) | YES — regulatory | Compulsory BIS Standard Mark Scheme-I licence for IS 16444 Pt1 (and Pt2); latest amended standard applies from BIS-notified date; domestic-for-export exempt; BIS certifying/enforcing authority | Procedural | BIS licence via Manak Online; factory inspection; S4 product manual | NONE (no product/manufacturer yet) | Applies to meter manufacturer/importer, not chip alone; productisation partner + licence scope (S4 §6) needed |
| R26 | CEA (Installation & Operation of Meters) Regulations, 2006 as amended 2022 and **2026** (S11, S12) | YES — deployment/regulatory | Reg. 4(1)(b) (2026): consumers in communication-network areas supplied with smart meters conforming to relevant IS within Central Govt timelines; beyond-IS current capacity → remote-reading/smart meter; no-network areas → SERC-allowed prepayment meters; AMI shall include prepayment functionality + interoperability per CEA guidelines. (2022 text had "smart meters working in prepayment mode"; 2026 removes prepayment as the mandated supply mode while keeping AMI prepayment functionality — verify final Gazette text before relying.) | Procedural / functional | DISCOM/SERC compliance; utility tender | NONE | Product implication: prepaid capability must exist in AMI system; whether in-meter or HES/MDM is a tender/architecture decision, not settled by SoC alone |
| R27 | CEA functional requirements / technical specifications for smart meters (June 2013 origin of IS 16444/15959) + CEA AMI functional requirements (Aug 2016, cyber security) (S13; origin noted in S1 lineage/CP005) | REFERENCE / tender-invoked | Functional + AMI cyber-security expectations (access/authorisation control, event logging, hardening, network security topics per S13) | TBD-owner/tender | Tender compliance matrix | NONE; original CEA 2013 document not retrieved from an authoritative accessible source in CP007 | Obtain CEA AMI functional requirements + any current CEA interoperability guidelines; do not reconstruct from secondary summaries |
| R28 | RDSS (Revamped Distribution Sector Scheme) + Model SBD for AMISP (S13–S15) | CONDITIONAL — market route, not a product standard | Scheme funds DISCOM smart metering via AMISP DBFOOT model; SBD incorporates cyber-security practices (MeitY/CERT-aligned per S13), MDM interfaces (IEC 61968 topics per S14); meter technical requirements flow from IS 16444/15959 + DISCOM RFP-specific specification | TBD-tender | DISCOM RFP compliance; AMISP qualification | NONE | No single accessible "RDSS meter spec" with numeric limits was found in authoritative sources; treat RDSS as procurement route. A target DISCOM/AMISP RFP is required before freezing comms, prepaid, SLA-driven features |

## 3. What is accessible vs paywalled (summary)

- **Accessible authoritative:** BIS scope previews (IS 16444 Pt1,
  IS 15959 Pt2, IS 15884:2024), BIS ETD 13 programme/edition status,
  BIS Product Manual Oct 2026 (procedure + clause map), IEC catalogue
  scope/edition pages, QCO and CEA amendment Gazette texts (via
  tracker reproductions — verify on egazette), MoP/REC RDSS scheme
  documents, CPRI lab scope.
- **Paywalled (licensed purchase required for any limit/clause
  detail):** full text of every IS and IEC standard in §2, including
  all amendments. BIS previews stop at scope/references; IEC pages
  stop at catalogue abstract. Clause *numbers* above come from the
  accessible Product Manual map, not from the standards themselves.
- **Not found authoritatively accessible:** CEA June 2013 smart-meter
  functional/technical specification as a standalone current document;
  a standalone RDSS numeric meter specification; DISCOM tender specs
  (by nature project-specific). These are owner/tender inputs, listed
  as gaps, not filled from blogs.

## 4. Licensed-document procurement list (no purchase made)

Priority 1 = blocks accuracy/security traceability. Verify amendment
inclusion and transition dates in the BIS store/Gazette at order time;
order the amended/consolidated text, not the base year alone.

| Priority | Exact document | Why / rows unblocked |
|---|---|---|
| P1 | IS 16444 (Part 1):2015, *a.c. Static Direct Connected Watthour Smart Meter Class 1 and 2 — Specification*, with Amendments 1–4 (Reaffirmed 2020) | R1–R16 primary product standard |
| P1 | IS 13779:2020, *ac Static Watthour Meters Class 1 and 2 — Specification* | R11 accuracy tables, R3–R5, R9 construction/test clauses |
| P1 | IS 15959 (Part 2):2016, *Data Exchange for Electricity Meter Reading, Tariff and Load Control — Companion Specification: Part 2 Smart Meter*, with Amendments 1–3 (Reaffirmed 2021) | R13/R18 object model, security, firmware upgrade, protocol test |
| P1 | IS 15959 (Part 1):2011, *…Companion Specification: Part 1 Static Energy Meter*, with Amendments 1–6 | R17 base companion profile |
| P2 | IS 15884:2024, *Alternating Current Direct Connected Static Prepayment Meters for Active Energy (Class 1 and Class 2) — Specification* (First Revision) | R8/R10/R12 invoked electrical/EMC/load-switch clauses |
| P2 | IS/IEC 62056-5-3:2017 (DLMS/COSEM application layer), IS/IEC 62056-6-1:2017 (OBIS), IS/IEC 62056-6-2:2017 (COSEM interface classes) — exact BIS adoption titles per S3 | R22 DLMS implementation detail |
| P2 | IS/IEC 62056-46:2007 (HDLC data link layer) and/or IS/IEC 62056-4-7:2015 (DLMS/COSEM transport layer for IP networks), depending on transport decision | R14/R22 |
| P3 (if IEC route) | IEC 62052-11:2020, *Electricity metering equipment — General requirements, tests and test conditions — Part 11: Metering equipment* (Ed. 2.0) | R23 |
| P3 (if IEC route) | IEC 62053-21:2020, *Electricity metering equipment — Particular requirements — Part 21: Static meters for AC active energy (classes 0,5, 1 and 2)* (Ed. 2.0) | R23 accuracy |
| P3 (safety design) | IEC 62052-31:2024, *Electricity metering equipment — General requirements, tests and test conditions — Part 31: Product safety requirements and tests* (Ed. 2.0) | R4/R9/R23 safety architecture |
| Owner/tender input (not BIS purchase) | CEA AMI functional requirements / interoperability guidelines (current edition); target DISCOM/AMISP RFP technical specification under RDSS SBD; utility tender if non-RDSS route | R26–R28; decides comms, prepaid location, events, SLA features |
| Explicitly do not procure for new design | IEC 62053-23:2020 (withdrawn 2026-11-06 per S9); IS 16444 Pt2 / IS 15959 Pt3 unless variant approved; superseded IS 13779:1999 / IS 15884:2010 except for edition-chain archaeology | R21/R24 |

Already accessible, no purchase needed: BIS Product Manual
PM/IS 16444 (Part 1)/6 (Oct 2026) (S4) — re-download at licence
application time as it revises with amendments.

## 5. Verdicts / gates

- Standards identification + applicability: **PASS** (authoritative
  accessible sources, §1–§2). Clause-level mapping: **PARTIAL PASS**
  via Product Manual clause map; clause *content* still licensed.
- Numeric-limit traceability: **BLOCKED** on P1 procurement (owner).
  No accuracy/creep/starting/EMC/insulation/RTC/load-switch/
  power-consumption claim is made or implied; Class 1 remains a
  target.
- Edition-chain risk flagged: Amdt 4 to IS 16444 Pt1 (2026) +
  IS 13779:2020 / IS 15884:2024 invocation via Oct 2026 Product
  Manual supersede CP005-era assumptions; confirm transition dates
  from BIS Gazette at procurement.
- Regulatory route clarified: QCO 2023 makes BIS Scheme-I licence
  compulsory for the finished meter (R25); CEA 2026 amendment keeps
  IS-conforming smart meters + AMI prepayment functionality/
  interoperability while dropping mandated prepaid supply mode (R26,
  verify Gazette). RDSS is a procurement scheme via AMISP SBD +
  DISCOM RFP, not a standalone numeric meter spec (R28).
- Security: ROM provisional root-of-trust preference stands;
  **Ed25519 BLOCKED** (3–6 KB vs 1,666 B reserve) — directly blocks
  evidencing IS 15959 Pt2 advanced-security/firmware-upgrade rows
  (R18) at production grade. Decide ROM/eFuse scope before freeze
  confirmation or scope first silicon integrity-only (CP006).
- Owner decisions queued: (1) approve P1 licensed procurement;
  (2) comms architecture WAN/NAN/CPCM (R14); (3) prepaid in-meter vs
  HES/MDM (R15/R20/R26); (4) BIS-only vs BIS+IEC route (R23);
  (5) target DISCOM/AMISP RFP or utility spec (R28);
  (6) ROM/Ed25519 security scope (R18).
- No git push made (per task). No document purchased.
