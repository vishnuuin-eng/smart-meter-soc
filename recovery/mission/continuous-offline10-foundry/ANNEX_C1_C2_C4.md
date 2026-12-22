# Annex — flicker ratio / share / breakeven tables (external extract)

**Private / NDA channel only; `public_safe=False`. NOT SENT.**
Clean extract prepared for attachment to the corrected foundry query
pack. Simulation only (PDK models, no silicon correlation). SNDR
figures are estimated from noise density, not measured on silicon.
The 85 dB @ 201 mVpk pair is a provisional internal target, not a
customer or regulatory specification. Sender/recipient/confidentiality
marking: `OWNER_FILL` (see pack header).

Definitions: C05 folded-cascode OTA sizing, follower operating point,
Vdd 3.3 V; in-band 25–500 Hz input-referred e_n; flicker ND =
2× in-band e_n; non-flicker ND allowance 3.25 µVrms is an internal
estimate [E].

## C1 — f1/f0 ratio across PVT (flicker ND µVrms, f0/f1, ratio)

| corner | −40 °C | 27 °C | 125 °C |
|---|---|---|---|
| typical | 4.53/15.39 (3.394) | 4.80/16.21 (3.374) | 5.18/17.33 (3.343) |
| ss | 4.86/16.51 (3.396) | 5.14/17.35 (3.377) | 5.53/18.52 (3.347) |
| ff | 4.23/14.37 (3.392) | 4.50/15.16 (3.372) | 4.87/16.27 (3.340) |

Ratio mean 3.371, range 3.340–3.396, spread 1.65%. Estimated SNDR
typical/27 °C: f0 87.8 dB, f1 78.7 dB @ 201 mVpk; at 20 mV both fail
(67.7 / 58.7 dB).

## C2 — flicker shares of in-band PSD (%)

Method1 = per-device noise vectors; method2 = const-W/L area×4
perturbation, share2 = (1 − PSD_x4/PSD_base)/0.75.

| group | share2 tt f0/f1 | share2 cold(ss/−40 °C/3.3 V) f0/f1 | share1 tt f1 |
|---|---|---|---|
| input 130/1.8 | 48.8 / 51.9 | 47.2 / 50.3 | 54.2 |
| fold 110/7.9 | 35.4 / 33.5 | 37.0 / 34.7 | 34.4 |
| mirror source 30/2 | 11.3 / 11.8 | 11.6 / 12.1 | 11.4 |
| mirror cascode 120/4 | ~0 / ~0 | ~0 / ~0 | ~0 |

Methods agree within 3.3 percentage points. (A previously circulated
mirror share near 4% was an artefact of a non-const-W/L deck and is
retired; correct mirror-source share is 11.4–11.8%.)

## C4 — sensitivity to true flicker multiplier k

NDtot = √((k·4.803)² + 3.25²) µVrms, @ 201 mVpk (20 mV dual, all fail):

| k | 1.0 | 1.25 | 1.52 | 1.75 | 2.0 | 2.5 | 3.0 | 3.37 |
|---|---|---|---|---|---|---|---|---|
| NDtot µV | 5.80 | 6.83 | 7.99 | 9.01 | 10.14 | 12.44 | 14.77 | 16.51 |
| SNDR dB | 87.8 | 86.4 | 85.0 | 84.0 | 82.9 | 81.2 | 79.7 | 78.7 |
| 20 mV dB | 67.7 | 66.3 | 65.0 | 63.9 | 62.9 | 61.1 | 59.6 | 58.7 |

Breakeven k* = 1.520. Dominant-device area factor to restore
breakeven at constant W/L and current, (k/k*)², lower bound only:
k=1.75 → ×1.33, 2.0 → ×1.73, 2.5 → ×2.71, 3.0 → ×3.90,
3.371 → ×4.92.
