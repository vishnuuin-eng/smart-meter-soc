# Mission100 Flicker-aware agent + design
2026-12-27 GF180 3.3V schematic only, layout gated, NO push, production HOLD, ≤105°C.
Owner: "All the flicker is failing / do flicker aware agent and design".
Verdict: agent built + candidates simulated [M]; flicker NOT closed at fnoicor=1
vs provisional budgets. 0 fully qualified. Yes it helps: it stops wrong levers.

## Agent (agent/flicker_agent.py, reusable)
R1 rank contributors first. R2 scale W AND L by s (WL×s², OP/gm kept);
m/W-only scaling invalidates decomposition (099 chopx4/mirx4 noise ROSE).
R3 OP/Idd validity gate rejects bad variants (099 sfdncl/mirl OP 0.71V).
R4 technique by location: input→chop/CDS, mirror→DEM/WL, fold/load→WL;
chop outside-loop dominant flicker buys little. R5 design to fnoicor=1,
f0 pass ≠ fix, foundry validation owed. R6 derive budget, label
provisional vs regulatory. R7 no double-pay chop+WL same contributor.

## Budget derivation [E] — key finding
ADC total noise @20mVpk/85dB provisional = 0.795 µVrms in-band.
BG noise multiplicative: budget = 24 µVrms (25% power alloc) / 48 µV
(100%) — Mission099 provisional 68 µV was already looser than SNDR spec.
Energy accuracy: 0.1% alloc = 1216 µV, 0.01% = 122 µV. So BG 245 µV
= 0.02% rms gain error: FAILS provisional SNDR-derived budget, PASSES
0.1% energy allocation easily. Owner must freeze which budget is gate;
agent does not relax it silently.

## BG contributor decomposition [M] tt27, 0.1–500Hz, f1, OP-valid all
Base 245.1 µVrms (f0 72.1). Variance shares: pfet 71%, nfet 29%.
Mirror group est 53%, nfet servo fold/casc 19%, servo input 5%, spc ~0%.
=> Chopping servo amp can remove ≤5% var: DROP chopping confirmed correct.
Candidates [M]: mir W&L×2 190.5, mir×3 178.8, mir+nfet×2 166.8,
all×2 160.1, all×2+Cvref4.7n 155.8 µV. Cvref alone 238.6 (filtering
1/f at 1Hz needs huge C — falsified as main lever). sin×2 240.8, spc×2 245.1.
DEM mirror estimate [E]: 168 µV alone, ~133 µV with nfet+sin ×2 —
still >68 provisional and >24 SNDR-alloc; ≈0.01% energy budget.
Next BG lever order: mirror DEM + mir/nfet WL×2 + foundry fnoicor query;
WL alone cannot reach 68 (needs share>92% scalable, actual ~76%).

## PGA/OTA [M] ss105 static plateau [U: no PSS/PNoise], inoise 0.1–500Hz
Unchopped base 18.21 µVrms (f0 5.74). Shares: nfet 76%, pfet 24%;
input est 10%, mirror est 10% => fold/tail nfet dominates.
input×2 17.51, mir×2 17.52, input+mir×2 16.75 µV (marginal);
fold×2 20.47 and tail×2 29.66 WORSEN (ro/transfer up — falsified,
agent rule: current-source WL scaling must be sim-verified, not assumed).
Chop is the correct primary lever here (096 chopped fold 0.508 µV,
SNDR20 86.69dB [M prior]); do NOT brute-force WL. Residual risk =
switch Ron/injection + fold, already bounded in 096.

## Design decisions
1. PGA/OTA: keep chop, no WL upsizing (area saved), guard fold margin.
2. BG: no chop; candidate = mirror DEM (design owed) + mir/nfet W&L×2
   (166.8 µV [M] without DEM) ; freeze budget (SNDR vs energy) owner call.
3. fnoicor: f1/f0 ratio BG 3.4×, PGA 3.2× — foundry query is highest
   leverage single item; design margins quoted at f1 until answered.
Retained: DEM circuit not yet designed/simulated, tran-noise/PNoise owed,
MC/layout/PEX owed, AFE not closed. Rerun: python3 scripts/run100.py
