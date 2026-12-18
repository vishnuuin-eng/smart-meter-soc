# Buffered Vcm/DAC reference — investigated, rejected (milestone 5x, 2026-12-18)

## Question

Step 16 fixed the modulator limit cycle with a 50 µA resistive
divider (25k/8k/8k/25k) + 40 pF decap (165 µW, ~0.008 mm² decap).
Buffered Vcm was tracked as the production alternative. Can three
scaled followers beat it on PPA?

## Design tried (`ref_buf.spice`, kept for reference — not instantiated)

- Tap divider 5 µA (250k/80k/80k/250k) driving buffer inputs only.
- `buf_ota`: ota_fc_v3 topology (diode-connected cascode-mirror
  load) at Ibias = 1 µA — tail 8 µA, input pair 4 µA/side, output
  branch boosted ×4 (4 µA quiescent) for charge-dump recovery.
  13 µA supply per buffer; shared `bias_gen_buf` (bias_gen_lp ÷3).
- Decap halved: Cvcm 10 pF, Cvdacp/n 5 pF (20 pF total).

## Measured (ngspice, GF180MCU, `run_ref_buf_sims.py`)

DC op is excellent — offsets are common-mode, DAC span accurate:

| corner | vdacp | vcm | vdacn | supply |
|---|---|---|---|---|
| tt | 2.0576 V | 1.6571 V | 1.2568 V | 49.3 µA |
| ss | 2.0584 V | 1.6578 V | 1.2574 V | 47.3 µA |
| ff | 2.0570 V | 1.6565 V | 1.2563 V | 51.4 µA |

Span 0.8008 V (+0.10 % gain), vcm vs DAC midpoint −0.2 mV. But
supply 49.3 µA tt ≈ the 50 µA divider it replaces — current-neutral
at best, saving only decap area.

Transient is the failure. Charge-dump TB (1.5 pF slammed from
2.45 V onto vcm at 819.2 kHz, ~1.19 pC/cycle ≈ 1.8× the real
650 fC phi2 dump), vcm error after phi2 start, tt:

| variant | +50 ns | +200 ns | +381 ns (decision) | +534 ns (phi2 end) |
|---|---|---|---|---|
| buf_ota m48 mirror, 10 pF | +163 mV | +124 mV | +46 mV | −18 mV |
| + Riso 3 kΩ in loop | +164 mV | +126 mV | +48 mV | −17 mV |
| decap 2 pF | +192 mV | +34 mV | −74 mV | −76 mV |
| mirror widths ÷4 (m12) | +56 mV | +22 mV | −6 mV | −35 mV |
| + Miller 1 pF | +53 mV | +21 mV | −4 mV | −34 mV |
| + decap ESR 2 kΩ | +65 mV | +29 mV | −18 mV | −41 mV |
| input pair m24 (gm↑) | +89 mV | +60 mV | +31 mV | −2 mV |
| mirror-node cap 1 pF | +101 mV | +32 mV | −33 mV | −64 mV |
| divider 50 µA + 20 pF (step 16, in-modulator) | — | — | <1 mV (8 mV max) | <1 mV |

Root cause: at 1 µA branch current the cascode-mirror gate node
and fold nodes are slow poles; loop bandwidth into 10 pF is
~1 MHz with poor phase margin, so the follower rings for >1 µs.
A class-A buffer stiff enough (tau ≲ 100 ns, no ring) needs
several × the bias — strictly worse PPA than the divider.
Class-AB output stage (quiescent ≪ peak drive) is the only
buffer topology that can win; deferred as a later option.

## Decision: keep divider, re-trade current vs decap

Divider 50 → 35 µA (35.7k/11.4k/11.4k/35.7k), decap 40 → 60 pF
(Cvcm 30 pF, Cvdacp/n 15 pF) in sd_mod1/sd_mod2: Rth(vcm)
4 → 5.7 kΩ, tau 80 → 171 ns, spike 32 → 22 mV, residual ~1 mV at
phi2 end. Saves 15 µA / 50 µW (2.8 % of modulator supply) for
+20 pF MOS decap (~0.004 mm² est).

Modulator verification (run_mod2_sims.py, tt):
- DC +200 mV: density 0.244 (expect 0.250, n=131 — within the
  limit-cycle pattern noise seen across configs, 0.244–0.252),
  Idd 518 µA / 1.71 mW (was 533 µA / 1.76 mW at 5w: −15 µA,
  exactly the divider saving), out1 [1.57,2.23] V,
  out2 [1.56,1.82] V, vcm error at decision instant
  −2.5…+8.7 mV (step-16 divider: 8 mV max — no regression).
- Sine 2 kHz 200 mV: fitted 167.7 mV raw = 198.2 mV after
  sinc droop correction (−0.9 %, was −1.1 % at 5v), offset
  −0.2 mV, resid 2.6 mV rms, Idd 539 µA / 1.78 mW.
- ss/ff DC not re-run this step (sim host restarted mid-suite;
  divider is passive RC, corner risk low — re-run with next
  analog step).
