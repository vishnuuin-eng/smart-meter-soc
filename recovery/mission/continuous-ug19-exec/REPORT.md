# UG19 cap19 — FAIL, infrastructure stop 1/19; Phase B147 HOLD

Owner-approved 2026-12-22 09:55 IST, exact continuous-offline14-ug proposal:
UG-T2 = TOL-2 tolerances/maxstep 0.05n + `method=gear`, UG-T1 = TOL-1
tolerances/maxstep 0.1n + `method=gear`, trap TOL-1 mandated, contingency 0,
limits 500/500/50 unchanged, F6 FAIL retained, Phase B147 HOLD.

## Result [M]

- **G0 PASS 0 spent:** ngspice-42 identical; all 19 decks diff-whitelist clean
  vs archived counterparts; reused cap8 deck7 + T19 decks 1–2 hashes verified
  vs manifests.
- **Deck 1 `ug_F5_hot_im05_gearT2` (exact T19/U18 failing point, gear):
  rc=1, wall 39.9 s — `TRAN: Timestep too small; time = 2.3002e-05,
  timestep = 1.242e-23: trouble with node "pb_fold"`.** Gear did not rescue;
  abort is earlier than trap's 32.86 µs event, same node `pb_fold`.
- **Stopped per pre-registered rule:** spent **1/19**, contingency 0/0,
  **18 expire, no carry-over**, decks 2–19 never run, UG1–UG4 unevaluated,
  no e/Q extracted, no circuit verdict. No retry/tuning/third bundle.
- Independent verification **11/11 PASS** (`verification.json`).

## Interpretation [D]

Three trap bundles (TOL-2 plain, +itl4, intermediate+itl4) and now gear at
TOL-2 tolerances all collapse on this deck family. This strengthens the
discontinuity/model-region hypothesis over trap-ringing and triggers the
proposal's pre-registered recommendation: **UG0-stop** — extraction
qualification on this deck family/path should close rather than escalate to
circuit-perturbing or fence-voiding bundles. Any revival needs a different
deck family or measurement definition under a fresh proposal.

## Retained / unchanged

F6 FAIL retained; Phase B147 HOLD (never licensed by this path as-is);
adoption/architecture/freeze HOLD; F5 preferred research, candB fallback;
fnoicor=1 / 20 mV / tt σ FAIL retained; no AFE fit claim. PPA unchanged:
die 3.3×3.3 mm, logic 1.037 mm², SRAM 3.109 mm², AFE 4.77 mW, FW 14,718 B,
CPA unknown.

Owner next: UG0-stop confirmation or fresh different-path proposal; OP-1/
screen14/CHV26/host-build, foundry, AFE frame, SEC/DFT/POR remain separate.
Gates freeze/KLayout/RD-012/3-hourly unchanged.
