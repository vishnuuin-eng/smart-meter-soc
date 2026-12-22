# U18 cap18 contingency1 — FAIL, infrastructure stop 2/18; Phase B147 HOLD

Owner-approved 2026-12-22 09:35 IST, exact decks/gates/stop per
continuous-offline13-tol2 REPORT.md. Smart base `57031f9`, AEIC base `8b4342c`.

- **U0 PASS (0 spent):** ngspice-42 identical; reused cap8 deck7 + T19 decks
  1–2 hash-verified vs manifests; 19 deck constructions (17 planned +
  contingency + UM deck3 variant) diff-whitelist clean, itl4=50 sole added
  option; extraction column assertion in place.
- **Deck 1 `u_F5_hot_im05_ultraR` (U-R = TOL-2 + itl4=50): rc=1, 56.2 s.**
  `TRAN: Timestep too small; time = 3.286e-05, timestep = 2.74955e-23:
  trouble with node "pb_fold"` — identical abort time/timestep/node to T19
  deck 3. itl4=50 did not rescue: collapse is not Newton iteration exhaustion
  (or not only that) [D].
- **Contingency deck 1c `u_F5_hot_im05_ultraM` (U-M intermediate): rc=1,
  54.8 s.** `Timestep too small; time = 3.286e-05, timestep = 3.57053e-23:
  trouble with node "xota.no"`. Same switching event (32.86 µs), different
  symptom node.
- **STOP per pre-registered rule:** spent **2/18**, contingency 1/1 used,
  **16 expire, no carry-over, no retry/tuning/third bundle.** Decks 2–17
  never run; U1–U4 never evaluated (gates {} in results.json). No e/Q
  extracted from partial raws; no circuit verdict.
- Independent verification **13/13 PASS** (scripts/verify.py).
- F6 FAIL retained; Phase B147 HOLD; adoption/architecture/freeze HOLD;
  F5 preferred research, candB fallback; fnoicor=1/20 mV/tt σ FAIL retained;
  limits 500/500/50 unchanged. PPA unchanged: die 3.3×3.3 mm, logic
  1.037, SRAM 3.109 mm², AFE 4.77 mW, FW 14,718 B, CPA unknown.

Licenses: nothing. Extraction qualification remains open; TOL-1 convergence
still unfenced (U1 unevaluated). Next is a fresh owner decision only:
U0-stop, or a new bounded proposal (offline13 reserved U-G gear cross-method
with damping-bias caveat; any bundle is new and needs fresh approval).
Raw decks/logs retained locally; text/results/scripts pushed.
