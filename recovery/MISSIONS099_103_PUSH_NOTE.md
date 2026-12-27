# Missions 099-103 push note (2026-12-27, owner authorized: "Push 099-103 first, then flicker")

Candidate/research evidence only. Production baseline unchanged, REQUIRE_MANIFEST off,
AFE schematic NOT closed, layout gated, production HOLD, POR42 not executed.

- 099 BG only: trim MC 127/128 (ff seed721 -40C curvature fail), +0.4mV target
  candidate 24/24 worst, detector hysteresis 4-7mV retained, chopping DROP,
  flicker FAIL retained (245 uVrms fnoicor=1 vs 68 provisional).
- 100 flicker-aware agent: contributor ranking, BG mirror 53% variance,
  PGA chop correct lever, budget derivation.
- 101 BG DEM+WL: ~133 uVrms est, ripple 76 uVpp with external 470pF (superseded
  by 102 on-chip), foundry query prepared not sent.
- 102 BG on-chip SC notch+DEM: external cap eliminated, ripple 27 uVpp,
  flicker NOT closed.
- 103 budget freeze: SNDR20 >=85dB incl BG noise binding; incl BG SNDR20
  78.1dB hidden gap, candidate 81.8-82.3dB est. No spec relaxed.

ZIPs verified on disk, unzip -t clean, staged byte-identical to ZIP sources
(paths normalized to recovery/); logs/ and __pycache__ excluded as regenerable:
- AEIC-AUTONOMY099-2026-12-27.zip 3.5MB SHA-256 a2decccb3dc5f70baef982d8882635d98f057f5857f36a80cbd6d66f2a5bf44f
- AEIC-AUTONOMY100-2026-12-27.zip 77K SHA-256 e706014f6bff504c1a3829baefbcc271307c1189676e756e8c12367557948d5a
- AEIC-AUTONOMY101-2026-12-27.zip 104K SHA-256 a367b687cec4f6d09b3b60c27ba8c5a60d5a793f7a0fbb144e152f3227586e1c
- AEIC-AUTONOMY102-2026-12-27.zip 119K SHA-256 8fd88c705eb11abc6e1c7d7424a92aba205ac8bc32e0d93c008f397060d5ce75
- AEIC-AUTONOMY103-2026-12-27.zip 297K SHA-256 bafa3055c7e4f6543d21b3b342a3b5fc30f46d9478c56e6a00a55d97934b39b3
