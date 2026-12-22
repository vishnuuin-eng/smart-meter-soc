# Authorization request screen14 (separate; not approved)

## Objective
Deterministic realizability screen of balanced +5% W/L (mp1/mp2 +
mpref/mpout) and input-only growth vs C05: grid rounding, PM, SC settling,
systematic offset. Root-cause note: this tests a fragile arithmetic
hypothesis (gate 5,397.67 um2, spare 2.33; sigma_tt est 0.6920-0.6946,
sigma_cold 0.9193-0.9206 mV; f1 78.95 dB, still 6.05 dB short). It does
not disposition flicker or offset MC. Entry criteria unmet under recommended
M-B (MC entry sigma_est <=0.665 tt / <=0.8835 cold; shortfall ~27-37 uV),
so recommendation is HOLD unless owner directs or picks M-A/M-C/M-D.

## Budget
Stage 0 cap0 checks first; Stage 1 cap14 = 2 variants x 6 conditions
(tt/27, typ/125, ss/125, ff/-40, cold ss+V3.0+T-40, hot ff+V3.6+T125)
= 12 + 2 infrastructure contingency. MC 0. Screen PASS grants no MC entry.

## Dependencies
Sigma policy pick (M-B recommended / M-A / M-C price-first / M-D stop);
cold sigma limit 0.93 mV ratified or replaced; rounded-grid geometry;
C05 same-tolerance anchors (missing anchor = ABSTAIN).

## Acceptance / stop
Stage 0 STOP at 0 spent if rounded gate >5,400 um2 (known rounding case
5,400.40). Gates: PM >=28 deg (C05 min 28.32), SC <=500 uV class (C05 cold
anchor 432.5 uV), no systematic-offset regression vs anchors, rounded gate
<=5,400 um2. First gate failure stops; no threshold edits.

## Impact
Electrical: evidence only, no adoption. PPA if later adopted: gate area
+60.27 um2/OTA class, layout +0.90-1.45 k um2 [E], power ~unchanged [E],
AFE fit still unproven. CPA: 14 verification evaluations; headline UNKNOWN.

## Approval wording
"Approve sigma policy M-[B/A/C/D] + Stage-0 cap0 + screen cap14 (12+2),
0 MC, gates as stated. MC and adoption separate later."
