# MISSION004 CONDITIONAL_PASS
Base smart 804bfa9 AEIC a9a7c5f (heads per mission003 audit; verify on push).
- Auth: 12/12 bypasses reproduced failing-first; typed deny-default single boundary, durable replay/budget, 38/38 tests. Legacy originals in mission/ NOT patched in-place (guarded copies in auth/legacy/) — promotion is next routine step, so A=CONDITIONAL_PASS not full.
- Cascode 1:4: simple fails Rout 118-256k; wide-swing WS W40/L1.5 err+0.20% Rout1068k Vov221/208mV compliance~0.36-0.39V, PVT pass (W36 sibling), MC sigma0.43% n=12. 78 decks.
- Layout: W40/L1.5 common-centroid 45 PCells bbox4449um2 Magic DRC0 hier+flat, LVS PASS unique, cap-PEX 318.5fF, postlayout err+0.196% Rout1081k, mutations 5/5 LVS-detected. KLayout foundry BLOCKED deck/tool mismatch (flat via rules 0 viol partial; deep Heap-lost; antenna API missing) + binary lost in env reset.
- R-PEX: extresist BLOCKED env (libGLU), sheet-R provenance documented, analytic R bound in physical/.
- Learning: LUT marginal 4 vs blind 13 evals/4 tasks, amortized 15 vs 13 break-even ~4.9 tasks; analytic 5 total but 1/4 fail. No general claim.
- Smartmeter: chop cold H1+H3 confirmed, FAIL retained; AFE 396 vs 330 no fit; f1/20mV FAIL retained.
Reserved: POR42 C35 PhaseB screen14 foundry adoption freeze tapeout RD012 G0.
PPA unchanged die3.3x3.3 logic1.037 SRAM3.109 AFE4.77mW FW14718B CPA UNKNOWN.
Next: promote auth/retire legacy in-place, restore KLayout>=0.30 (owner install), extresist R-PEX, W40 full PVT+MCn>=30, compact 2-row layout.
