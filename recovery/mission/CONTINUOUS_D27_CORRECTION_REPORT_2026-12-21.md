# Continuous checkpoint — D-27 Ron arithmetic correction + offline layout/IP (2026-12-21)
Verdict CONDITIONAL_PASS offline; OWNER_APPROVAL_REQUIRED. Prior smart 9f82ffa AEIC 4fd85c6.
REG BLOCKED G1 34/248, remaining budget NOT executed, disposition owner. AZ60/blind18 unapproved.
## D-27 correction (flag owner)
Contract §3/§4 + REGISTRY_GAPS GAP-SW-01/02: Ron ≤30Ω superseded (1005x arithmetic error) -> 30.1kΩ Int1 / 241kΩ Int2, formula/inputs unchanged, banners preserve history. Acceptance freeze still owner-gated; no design/live decks. Injection/feedthrough size switch, dummy-only FAIL, bottom-plate BLOCKED measurement, leakage/feedthrough/kTC caveats retained.
## Offline layout/IP/AEIC
Switch layout primitive model+tests 3/3 PASS: gate Wn2 2.55um2 vs 30ohm-sized 179.6 (70x); cell factor3-5 [E/U] x24 [U] 0.00025 vs 0.0172mm2; D-27 area LS/routing-dominated. No fit claim. GAP-SW unregistered pending measured error.
PPA unchanged die3.3 logic1.037 SRAM3.109 AFE4.77mW FW14718 CPA unknown. fnoicor1/20mV FAIL retained. Gates adoption/flicker/freeze/KLayout/standards/RD012/3h unchanged.
Owner next: REG G1 disposition; freeze corrected D-27 acceptance; AZ60/blind18.
