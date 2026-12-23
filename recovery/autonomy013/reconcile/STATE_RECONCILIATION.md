# AUTONOMY-013 State Reconciliation — through Mission016

Date: 2026-12-23. Production NOT approved. Blockers: 12 parents open / 0 retired
(unchanged by Missions 013–016). Reserved owner gates unchanged: POR42 execution,
Phase B, screen14, foundry send (S1 + OWNER_FILL), freeze signing,
tapeout/fabrication, spec relaxation, production adoption.

## Repo heads (verified by list_commits after push)

| Repo | Before | After Mission016 push |
|---|---|---|
| vishnuuin-eng/smart-meter-soc (main) | e832af7 (Mission015) | 4206b06513c4f5bcbd8508270e19bbee691f6f74 |
| vishnuuin-eng/ai-analog-engineer-research (main) | 10e6acd (Mission015) | d88ad1a324d8db236525af52890080a57b0b191d |

Mission016 push: same 124 UTF-8 text files (730,152 bytes) under
`recovery/mission016/` to both repos; paths confirmed absent remotely before
push (no divergence); no sync-record or binary files in the staged set, so
nothing excluded. Sync record written adjacent to the stage dir
(`mission016_stage.muse-github-snapshot-sync.json`, 2 entries × 124 paths).
Both write approvals were granted (no timeout).

## Corrections to 012-era claims

- **Chopper**: 012 said real MOS switches FAIL catastrophic (011 all-corner PASS
  was ideal-switch only). Superseded: 013 39× improvement (tt/ff125 PASS, cold
  FAIL), 014 shrink point 4/5 corners (ff−40 +793 µV FAIL, fold starved), 015
  first all-corner nominal D PASS with fold restored (delayed branch chop;
  −295…+291 µV vs ≤500 gate) but fold excursion 3.44–3.49 V at ff. 016:
  offset 50 ns + diode-stack clamp → D tt −246, ff125 −313, ss125 −186,
  ss−40 −91, ff−40 +276 µV, excursion ≤1.87 V. **Nominal all-corner PASS
  (screen); device rating abs-max still UNKNOWN (foundry-blocked).**
- **Chopper MC**: not run through 015 (gated on excursion). 016 ran ff−40
  n=10: mean 310, σ 178, max 674 µV, |mean|+3σ = 845 µV → **FAIL, not
  qualified**; σ is 2.56× budget and 3σ = 535 > 500, so recentring alone
  cannot qualify. Futility stop, 20 runs unspent. Next: σ reduction
  (upsizing/Pelgrom, trim/cal) + recentre, then fresh MC.
- **PGA**: gain 8.000 measured (012) stands. Fixed-tt packet trim FAILs other
  corners (014); bipolar 10-bit packet DAC + sampled servo PASS as screen
  (015); do not shrink DAC (016). Flicker: 015 FAIL 83.65–84.63 dB
  (fnoicor=1); 016 input WL×2 + fchop 204.8 kHz → ss125 SNDR20 est. 86.24 dB,
  tt 87.15 dB, +468 µm², power same — **conditional estimate pass only;
  CHOPPED_NOISE_BLOCKED retained**, ss−40/ff−40 and 204.8 kHz packet/demod
  timing unconfirmed.
- **Firmware**: 012 integrated 16,016 B reserve FAIL stands; 013 overlay
  14,708 B PASS **isolated only**. Base 14,718 B, 27 B margin to 10% reserve
  gate. Integrated-with-security fit still FAIL/open; overlay slot allocation
  is an owner decision.
- **ADC 20 mV / flicker**: still FAIL as measured (20 mV ~70.9 dB, ceiling
  72.77 dB; fnoicor=1 OTA SNDR ~78.5–78.7 dB vs 85; k ≤ 1.320). All
  ≥85 dB SNDR20 numbers to date are estimates behind CHOPPED_NOISE_BLOCKED.
  85 dB target not relaxed; sensor scaling freeze still owner-pending.
- **AFE area**: worsened. Nominal 0.396 mm² vs 0.330 mm² keepout (ledger
  roll-up ~0.36 defective, restated). Option C usable margin +7.864k µm² →
  **−6.452k µm²** after 016 chopper delta ×3 (+14.316k nominal); ×6
  −20.393k. No fit claim; keepout renegotiation is an owner decision.
- **Routing**: detailed routing never converged; preserved log ends iteration
  4 at **259 violations** (231 @ iter5 UNVERIFIED — do not cite). RTL freeze
  unsigned, A0–A4 not launched.
- **POR/startup**: raw overshoot FAIL retained (vref 2.32–2.73 V vs 1.216 V;
  raw ≤50 mV limit FAILs 6.6–8.1×). Soft-start/controlled-enable screens
  contain it preliminarily; no bias_valid in FW/RTL; POR42 execution
  owner-reserved with fills outstanding.
- **Security**: CRC-only FAIL stands; authz+audit+keychange 838 B host-build
  excludes crypto/DLMS glue/session/NOR/RTL, real cost higher.
- **Physical verification**: Magic DRC 0 / netgen LVS PASS / PEX on mirror &
  reference cells stands; **KLayout foundry DRC BLOCKED** (deck crash, not a
  pass) throughout; AFE layout/LVS/PEX beyond cap array incomplete.
- **AEIC**: R10 gate seeded 016 (13/13, tests 12/12), KB-CHOP-007, registry
  16→17; CPA UNKNOWN. RD-011B still blocked on owner's Python 3.13 rerun;
  RD-012 on hold; F5 preferred research candidate, production adoption HOLD.

## Metrics baseline (through Mission016)

| Metric | Baseline | Status |
|---|---|---|
| Chopper D, nominal 5 corners | −313…+276 µV (gate ≤500) | CONDITIONAL_PASS (screen) |
| Chopper excursion | ≤1.87 V (was 3.44–3.49 V) | rating BLOCKED/UNKNOWN |
| Chopper MC ff−40 | n=10, mean 310, σ 178, max 674 µV | FAIL |
| Chopper power | 0.78–0.97 mW (015) | measured sim |
| PGA gain | 8.000 | PASS (screen) |
| PGA SNDR20 ss125 fnoicor=1 | 86.24 dB est. (WL×2+fchop 204.8k) | CONDITIONAL, noise BLOCKED |
| ADC SNDR @201 mVpk | ~91 dB processed; F5 88.11 dB | PASS provisional |
| ADC SNDR @20 mVpk | ~70.9 dB (ceiling 72.77) | FAIL vs 85 |
| AFE area vs keepout | 0.396 vs 0.330 mm²; OptionC −6.452k µm² | FAIL |
| AFE power 3ch | 4.77 mW tt | measured sim |
| Firmware | 14,718 B base; 14,708 B overlay isolated; 16,016 B integrated | integrated FAIL |
| Routing violations | 259 (iter 4, preserved log) | FAIL |
| POR raw overshoot | vref peak 2.32–2.73 V | FAIL (gating proposed) |
| Blockers | 12 open / 0 retired | — |
| KPI / CPA | 31/51 (002); CPA UNKNOWN | — |

Failure detail: `FAILURE_REGISTER.json` (15 entries: 6 FAIL, 5 BLOCKED,
4 CONDITIONAL_PASS, 0 PASS, 0 NOT_RUN). This autonomy013 directory is local
only — not pushed (parent to push).
