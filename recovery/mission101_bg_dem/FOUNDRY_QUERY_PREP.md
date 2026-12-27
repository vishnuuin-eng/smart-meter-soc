# Foundry fnoicor query — PREP ONLY, DO NOT SEND (owner gate)
Status: prepared Mission101 2026-12-27. Sending needs owner S1 channel
choice + OWNER_FILL + explicit send approval. Not sent.

OWNER_FILL: sender/org ___ recipient/channel ___ NDA ___ process/PDK
option ___ volume ___ deadline ___ ChipIN/company ___

Questions (GF180MCU, pfet/nfet_03v3 noise models):
1. Is fnoicor=1 the foundry-intended flicker correlation setting for
   signoff, or a pessimistic option? What silicon correlation data
   supports KF/AF/EF for 03v3 devices at W/L used (mirror 12/4,
   input 10-20/4-8, fold 5-10/8-16)?
2. Measured 1/f noise PSD at 1/10/100 Hz for pfet_03v3 vs model
   fnoicor=0/1 (our BG vref 0.1-500Hz: 72 uVrms f0 vs 245 uVrms f1,
   ratio 3.4x; PGA inoise ratio 3.2x). Which should design margin use?
3. Does model flicker scale with total WL incl. multiplier/par, and
   is there a validated DEM/chopping residual guidance?
4. Pelgrom coefficients (AVT, beta) for pfet/nfet_03v3 and ppolyf_u
   for mismatch MC qualification.
5. Any qualified low-flicker device option (thick-oxide / larger-L
   characterization) recommended for references at 3.3V?
Impact statement: f1 vs f0 decides whether BG DEM+WL (~130-160uV
static, DEM residual model) meets provisional budgets or energy-only
budget; highest-leverage single answer.
