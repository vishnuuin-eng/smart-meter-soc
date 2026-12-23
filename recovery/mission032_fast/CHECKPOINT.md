# Mission032 fast — GDS backend + bias recenter + trim test (owner: complete fast)
ngspice 36 decks rc=0 (10 Rnb sweep + 4 trim + 22 MC). Corners FF -40/+105C max. KLayout 0.30.14 foundry DRC.
## Bias recenter clean029 nominal D uV (Rnb sweep, nb_cascn)
25k: hot -490.8 cold +92.5 | 35k: -482.8/+99.3 | 45k(base): -481.8/+114.6 | 60k: -429.9/+168.1 | 80k: -417.1/+169.1
Rnb lever weak (~+65uV hot for 45->80k, cold worsens +55). MC at 35k seeds101-111: ff105 mean-498.2 sd96.2 screen786.7 FAIL max632.9; ff-40 mean+80.0 sd103.4 screen390.3 PASS. vs base clean 793.3/409.7 — no closure. Bias recenter alone FAIL.
## Trim test core125+A (mission026 decks, 125->105C)
code0: hot -360.9 cold +207.7 (matches core125 nominal, zero-code loading negligible)
code+14: hot +158.0 cold +601.2. Shift +518.9 hot / +393.5 cold = +37.1/+28.1 uV/code, sign POSITIVE as predicted, magnitude >20uV estimate. Trim actuator WORKS; per-die code ~+5 centers nominal (interp hot~-176 cold~+348). IDD 0.287-0.288mA (+~65uW vs no-trim deck).
## Layout GDS backend
gen_gds.py (klayout.db, no glayout/ALIGN install needed): clean029 finger arrays ABBA+dummies INP/FOLD/NCASC/PMIR/PCASC/TAIL, top 332x108um, GDS 105KB.
Foundry DRC: FAILURE 1334 violations best iteration (CO.1 contact 1052, CO.8 137, DF.13/14_MV 137, density 8). Off-grid fixed by 0.02 snap (3442->1334). Contact exact-size rule not yet satisfied — cell generator needs PDK contact/enclosure table, not guessed geometry. NOT LVS-clean, NOT full OTA.
## Verdict
CONDITIONAL: trim proven direction+magnitude, bias recenter insufficient, GDS backend generates but DRC FAIL. Next: per-die trim MC with code~+5..7 on clean029, contact-rule table from PDK, then DRC iterate. Production HOLD, blockers unchanged.
