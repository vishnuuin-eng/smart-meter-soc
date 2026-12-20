# GF180-SMART-METER-RECOVERY-001 — Checkpoint 005
Owner: APPROVE BOUNDED CONTINUATION, NOT DESIGN SIGNOFF. Resume
CP004 fd7bddd + 5bg 058274c. 1-bit 2nd-order ΔΣ retained, no new
architecture, evidence preserved, failures not re-specified away.
No production/compliance/silicon/tapeout claim.

## A. Decision: CONDITIONAL_PASS bounded work; ADC provisional qual FAIL on flicker; OWNER_APPROVAL_REQUIRED
EDA Magic qualified/KLayout DRC BLOCKED. Analog cap/resistor PASS
(Magic/netgen scope). Digital freeze candidate ready, routing NOT
launched (freeze confirmation owner gate). Product/security
matrices done, security production FAIL.

## B. PPA / memory / accuracy
Die 3.3x3.3mm, SRAM 3.109mm2, keepout 0.33mm2, AFE 4.77mW tt
cited (no new total). Logic 1.029->1.037mm2 (+182 cells +0.8%,
HPF fix now in synth; CP004 synth predated it), 37,030 cells,
STA setup tt/ss/ff +60.81/+57.09/+60.91ns unchanged, hold
-0.50/-1.08/-0.30 pre-CTS. FW 14,718B reserve 1,666B unchanged.
Cap CC v3 0.02975mm2/ch x3=0.0893 of keepout. R-EN 0.454% vs
proposed unconfirmed 0.5% (not re-verified CP005). R-SNDR below.

## C/D. Streams (cp005_eda/, cp005_adc/, cp005_digital/,
cp005_product/, adc/layout_cp005/)
1. EDA CONDITIONAL_PASS: workspace Magic 8.3.715 FUNCTIONAL
(DRC+extract 0 err); system 8.3.105 segfaults gf180mcuD tech.
KLayout 0.28.16 deck crashes V1.1 Heap lost exit1 BLOCKED; pip
0.30.14 module-only. PDK gf180mcuD 354ca965 verified.
qualify_env.sh restart-persistent gate (functional, workspace
restore only, never sudo/apt) verdict CONDITIONAL_PASS; run
after every VM restart. Apt restore exact command documented,
approval-gated, NOT run. D-05 open for KLayout.
2. ADC FAIL flicker / PASS white+slew+ref-thermal+comp-delay:
measured ngspice OTA e_w15.67nV/rtHz tt, flicker corner
62.8kHz tt, e_n(100Hz)385nV/rtHz. White in-band ND2.72uVrms
=77.9uV/sample, +kT/C 100.8 total < CP004 baseline 118.7;
227uV/sample case was category error (differenced, lag1 -0.50).
White-only predicted 92.65dB 32/32 @201mV [estimate].
Flicker ND13.36uVrms in-band tt -> predicted 80.15dB median
0/32 @201mV, 60.15 @20mV [estimate from measured spectrum;
PDK-model flicker, not silicon-qualified]. 201mV provisional
qual therefore FAILS incl. flicker; 20mV FAIL retained.
Slew measured 12.9-29.4V/us >17x proxy, settling <=83uV ss.
Ref divider sigma11.73uV negligible thermal; supply-noise
BLOCKED (divider on VDD, ~1.0x input-referred, no spectrum).
Comparator delay 67.9-96.0ns PASS. Offset factor 2.0x not 1.0x
(DC sd ~2.46mV predicted, DC-only). No ADC closure.
3. Digital: D-22/D-23 PASS closed (tb_hpf, synth post-fix).
Host 12 suites/320 checks + tb_soc_fw PASS. D-28 creep-Q
reproduced fw-policy zero RTL impact, patch proposed+tested on
copy not applied, nonblocking freeze. Freeze candidate
CP005-FREEZE-CANDIDATE-1 33 SHA256 aggregate 7ed375ae..b166f,
confirmation BLOCKED owner. A0-A4 NOT LAUNCHED; runbook
identical constraints/early-stop/evidence template/A0 probe
defined. D-02/D-25 FAIL/NOT_STARTED; 259@iter4 historical,
231 UNVERIFIED.
4. Analog PASS Magic/netgen scope: cap CC v3 dummy ring TIED
DRC0 extract0 LVS match uniquely, PEX ratios Cf/Cs2.00137
Cf/Cd1.99950 Cs/Cd0.99906 NOMINAL ONLY, dummy coupling
4.47-4.64fF/port (dummy_vcm must be quiet). ppolyf_u_1k PASS.
Folded R2 extracted 1071.94/1072um -0.006% DRC0 LVS match
0.00519mm2. Ratio 9.4035 non-integer unchanged, segmented trim
documented not implemented. Mismatch NOT qualified (no cap
model, resistor MC placeholders) - none claimed.
5. Product/security: standards matrix IS16444Pt1:2015,
15959Pt1/Pt2, 13779:2020, IEC62052-31:2024, QCO2023; all
limits TBD-licensed-text none invented, clause trace BLOCKED
purchase. ROM recommended root-of-trust; eFuse 0.081mm2 5V
unqualified CONDITIONAL complement. Ed25519 3-6KB [est] vs
reserve1,666 shortfall 1,334-4,334B, stack exceeds margin;
relocation options quantified. Security production FAIL.

## E. Measured vs estimated
Measured: Magic/KLayout functional, cap/resistor DRC/LVS/PEX,
OTA noise spectrum/slew/ref/comp ngspice, synth/STA/regressions.
Estimated: SNDR predictions from measured noise via CP004
harness, Ed25519 size, eFuse budget. Inherited: AFE power,
R-EN. Blocked: KLayout DRC, supply noise, clause limits.

## F. Defects
See DEFECT_REGISTER CP005 update: D-26 split white CLOSED /
flicker FAIL new D-30; D-05 narrowed KLayout; D-22/D-23 closed;
D-28 characterized; D-02/D-25/D-27/D-29 open; D-31 supply-noise,
D-32 freeze confirmation.

## H. Owner approvals requested
(1) ADC flicker disposition: re-spec vs mitigation (K x~12 power
down for median 85dB+margin) vs flicker-model validation -
architecture change needs separate approval. (2) Apt restore
approval for KLayout 0.30.9. (3) Freeze confirmation (decide
ROM/eFuse first or integrity-only first silicon; changes RTL)
then A0-A4. (4) Licensed standards purchase. (5) Creep-Q patch.
Stop CP005.
