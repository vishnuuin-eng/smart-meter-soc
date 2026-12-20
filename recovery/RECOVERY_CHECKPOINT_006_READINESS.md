# GF180-SMART-METER-RECOVERY-001 — CP006 Readiness Report

**Decision: CONDITIONAL_PASS preparation; ADC flicker FAIL confirmed; OWNER_APPROVAL_REQUIRED.**
Resume f590057. 85 dB provisional + 1-bit 2nd-order retained; no re-spec/chopping/multibit.
No RTL modified, no routing begun, no privileged install executed, no signoff/tapeout claim.

## 1. Flicker validation — FAIL confirmed, mitigation candidate identified
Report: cp006_flicker/CP006_FLICKER_REPORT.md (scripts cp006_spice.py, cp006_transfer.py)
- Baseline exact: e_w 15.67 nV/√Hz, e_n@100Hz 385 nV/√Hz tt; in-band 6.55 µVrms,
  flicker ND 13.09 µVrms input-referred (CP005 13.36, fit artefact).
  Predicted SNDR @201mV 80.5 dB median 0/32; @20mV 60.5 dB 0/32 FAIL retained.
- PDK: BSIM4 fnoimod=1 ef=0.95 NOIA/NOIB/NOIC; default fnoicor=0 as-extracted.
  Worst-case fnoicor=1: NOIA ×10.9–12.5, ND 43.3 µVrms tt, SNDR ~70.3 dB.
  Dominant uncertainty ×3.3 ND; corner ±6%, temp −3/+4%. No silicon correlation.
- Dominant source = NMOS fold current sources, not input pair (1.77/6.55 µV).
  Fold W&L×2 ND 7.20 µV; ×4 (50/2→200/8) 4.98 µV. Input enlargement breaks
  SC settling W≥×2; NMOS/06v0 worse; current×2 −11% ND at ×2 power.
- SC transfer verified dx=a·vin+b·vdac+NG·e2−e1, Int1 factor 2.0×, aliasing 0.1%,
  Int2 ND 0.043 µV negligible.
- Candidate (owner-gated, NOT implemented): fold W&L×4 → 87.4 dB median 32/32 tt,
  87.1 dB 29/32 ss @201mV, settling unchanged, +0.024 mW/OTA, gate area
  2240→5240 µm². Fails fnoicor=1 (78.5 dB); no variant reaches 85 dB worst-case
  flicker corner (best 89.9 tt / 81.5 fnoicor=1 with settling error).
- Supply-noise, comparator-noise, Int2 concerns unresolved retained.

## 2. RTL freeze candidate — PASS verification, BLOCKED owner confirmation
cp006_freeze_a0/: 33/33 freeze + 67/67 CP005 manifest OK, aggregate 7ed375ae… match.
27 RTL files (21 PnR + 6 legacy). Constraints frozen die/core/keepout/density35/
fanout20/CTS/GRT/DRT12/20 SRAM/PDK 354ca965.
Must disposition before signing: security scope, ADC flicker path, switch interface.
Creep-Q firmware-only, does not block freeze.
OWNER_CONFIRMATION_FORM.md unsigned.

## 3. A0 routing — prepared, NOT launched
240 min hard cap, identical constraints, single diff DRT_OPT_ITERS 12→2,
early-stop (hash/env, GRT≠0, iter1≥iter0, caps, crash), evidence template mandatory.
A1–A4 conditional on A0 geography, separately authorized. Dry-run PASS, gate BLOCKED.

## 4. KLayout 0.30 — prepared, NOT installed (BLOCKED approval)
cp006_env_security/: target klayout_0.30.9-1_amd64.deb SHA256 a5e50f19…,
all deps already satisfied, simulate 1 upgraded/0 new/0 removed.
Install/verify/rollback scripts approval-gated, gate tests PASS. DRC still BLOCKED D-05.

## 5. Security/product
ROM provisional preferred root-of-trust, eFuse conditional 5V/unqualified,
Ed25519 NOT ready (3–6KB vs 1666B reserve, shortfall 1334–4334B).
No security RTL. Standards limits TBD-licensed, none invented.

## PPA
Unchanged: die 3.3×3.3mm, logic 1.037mm², SRAM 3.109mm², keepout 0.33mm²,
AFE 4.77mW tt cited, FW 14718B reserve 1666B. Fold×4 candidate +0.024mW/OTA,
+3000µm² gate area/OTA (estimated, not implemented).

## Defects
D-30 flicker Critical (mitigation candidate, corner policy open), D-31 supply,
D-32 freeze, D-05 KLayout, D-02/D-25 routing, D-27 switches, D-28 creep-Q,
D-29 provisioning/Ed25519, D-06 standards, D-01/D-09/D-20 open.

## Owner gates
1. Flicker: approve fold W&L×4 resizing+re-qualification? Flicker-corner policy
   (as-extracted vs fnoicor=1)? PDK/silicon correlation route?
2. Sign freeze form (security/ADC/switch dispositions + creep-Q) → authorize A0.
3. Approve KLayout apt install.
4. Licensed standards procurement.
Stop CP006 preparation. No production/compliance/silicon/tapeout claim.
