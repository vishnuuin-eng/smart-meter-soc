# AEIC–GF180 Persistent Mission — Daily Report 2026-12-21

**Verdict: CONDITIONAL_PASS bounded iteration; OWNER_APPROVAL_REQUIRED. No adoption/signoff/tapeout.**

## New verified progress
- Checkpoint reconciliation + durable mission records (MISSION, CURRENT_STATE, TASK_QUEUE, APPROVAL_LEDGER A1–A14, EXPERIMENT_LEDGER, DEFECT/CLAIM registers carried forward, RESEARCH_KNOWLEDGE_INDEX, NEXT_ACTION). Commits CP007 5500844, AEIC 632e72f, smart bb7b1a5. Master Plan v1.1/18 sprints/SMIC180 MVP unchanged, RD-012 HOLD, 3h job paused.
- CP008 independently verified: 17 equations PASS (tests 7/7 + 11/11), LUT 40,986 rows exact, holdout gm/ID p95 0.40% recomputed.
- Candidate C FF settling mechanism identified and fixed experimentally (F5), independent ngspice verification, budget 165/200 evaluations.

## Candidate C settling (PASS experimental, not adopted)
Mechanism: quasi-static asymmetric error, not dynamic tail. Output CM low, NMOS cascode triode (Vds 56mV << Vdsat 121mV ff), gain collapse at low Vout. nb_cascn=VDD−I·Rnb supply-tracking flaw affects all candidates at V3.6.
F5 = C input/fold unchanged, mirror reverted to A/B, Rnb 111k→140k.
- SC error tt/ss/ff: **11/11/11 µV** (B 100/103/432, C 118/111/596; limit 500)
- Stress T125/ff+125/V3.6typ/ff+V3.6: 13/138/26/210 µV (max stress 210 µV ff+V3.6, corrected Day2; 138 µV is ff+125 only) (B/C fail V3.6 ~1900)
- SNDR f0 tt/ss/ff 88.11/87.61/88.55 dB 32/32; PM 31.0/30.5/29.1°
- Power 0.5123 mW, gate area 4474 µm² (−28% vs B, −10% vs C, resistor excluded)
- AEIC router abstained (model PM/headroom penalizes mcasc shrink contrary to ngspice) — declared model limitation, ngspice decided; optimizer did not certify own output.
- Risks: shared bias_gen Rnb affects all six AFE OTAs, Int2/comparator OPs not re-verified; resistor ±20% tolerance not passed (regulated nb bias = production fix); layout/PEX open.

## Flicker (FAIL retained)
PDK semantics verified: fnoicor0 as-extracted default, fnoicor1 worst-case, NOIA ×10.9/×12.5, no percentile/lot qualification. Fold NMOS dominates. Sizing-only f1 closure needs ×5.3 PSD beyond C — PPA-implausible. Correction: CP002 chopping rejection was on superseded metric, not flicker evidence; chopping is only credible f1 architecture closure (owner-gated, analysis only). fnoicor1 ~78.5–78.9 dB FAIL all, 20mV FAIL all retained.

## PPA/CPA
Die 3.3×3.3mm, logic 1.037mm², SRAM 3.109mm², keepout 0.33mm², AFE 4.77mW tt cited, FW 14,718B 10.2% reserve. OTA F5 above. CPA headline unknown without telemetry.

## Blockers / owner decisions consolidated
1. Adopt F5 (after Int2/comparator OP re-verify + resistor tolerance/regulated bias decision) vs keep candB fallback.
2. Flicker-corner policy / foundry query / chopping investigation authorization.
3. RTL freeze signing → A0 routing (240min cap) — prepared, unsigned.
4. KLayout install approval.
5. Licensed standards, RD-011B Python3.13 rerun, G0, RD-012 HOLD.

## Next authorized task
Within approved scope: Int2/comparator OP re-verification under F5 bias + regulated-nb bias design study (preparation), reusable backlog P0 switches/comparator/bandgap. No adoption/freeze/install without owner.
