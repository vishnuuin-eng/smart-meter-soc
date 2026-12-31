# Mission152 — NE spreading only, no feature cut
2026-12-31. Owner chose NE spreading only. No RTL/feature/logic
reduction, BG x2 unchanged, PGA strips routing/decap only, no fill,
no push, production HOLD, 0 fully qualified. DRT NOT closed;
spreading alone does not beat Mission145/147 (218 violations).

## NE ranking [M, Mission151 DPL audit]
NE = x>=2247, y>=1785: 15,159 cells, 445,215um2, occupancy 58.3%.
By output-net hierarchy: flat CPU/soc 279,991um2 (63% of NE),
meter 91,314 (20.5%), droop 29,699 (6.7%), CIC v/i/n 30,215
(6.8%), LCD 8,002 (1.8%). Hotspot bins 170um: x2250-2590,
y2420-2920 at 62-79% occupancy.

## Mechanisms tried (all placement-only)
1. Soft local-density caps over NE (0.45) + east-mid (0.50):
   GPL utilization 105.1% ERROR — soft blockage area counts as
   fixed in this OpenROAD build. REJECTED.
2. Hard NE strip blockages (3 vertical + 1 horizontal, ~76k um2)
   + droop shelf-pack: DPL check FAIL 543 placed-in-rows
   (tap/endcap cells inside strips). REJECTED.
3. Soft hotspot cap x2250-2590 y2420-2920 @0.45 + droop pack:
   NE occupancy 58.3% -> 46.4%, droop/CIC/LCD moved out, but
   east-mid bins rose to 60-69% (hotspot shifted south), GPL
   density 0.540 -> 0.580, GRT stalled >12min in overflow
   iterations (Mission151 GRT: 3:51). REJECTED.
4. Droop shelf-pack only: 497 cells / 29,699um2 FIRM into sparse
   east strip x2745-2915 y395-1175 (0 failed). GPL backfilled NE
   with flat/meter/AES logic: NE occupancy unchanged 58.2%,
   global density 0.540, PDN unchanged class VDD300/VSS226
   (PDN stage identical to Mission151).

## Results variant 4 [M] vs Mission151 / 145 / 147
- Density global 0.540 (151: 0.540); NE local 58.2% (151: 58.3%).
- GRT (overflow iters bounded 10; 151 used 50): congestion 3104
  (M2 604/M3 942/M4 739/M5 819), wirelength 7.772Mum vs 151
  6.886Mum / 145 6.764Mum. WORSE. Unbounded GRT stalled >7min
  before bounding (151 full GRT 3:51, congestion 530).
- STA tt post-CTS: setup +53.92ns, hold +0.393ns, WNS/TNS 0
  (placement parasitics, RCX owed). ff/ss hold metrics carried.
- Antenna pre-repair ~1077 net entries in report; repair bounded
  off after GRT verdict (151: 924 nets pre, 6 remain post).
- DRT not run: GRT congestion/wirelength decisively worse, DRT
  would stall as Mission151; no DRT count claimed vs 147's 218.
  Not DRC-clean, no routed GDS.
- Audit: droop 497/497 in east strip, 0 in NE; PGA strips 0 cells
  (hard blockages retained); slow/interface pack from Mission151
  retained FIRM. Other logic backfilled NE (flat 293,610um2,
  meter 102,312, AES 25,842 in NE at DPL).

## Verdict
NE spreading only fails in this flow: density caps either break
GPL/DPL or shift the hotspot; moving one module is backfilled by
the placer. Total density 0.54 with NE 58% cannot spread to ~50%
without freeing area or reducing logic. Next lever remains small
NE logic optimisation (owner previously deferred) or accepting
218-violation DRT continuation class. Then DRT zero -> antenna ->
RCX/STA -> fill after routing.

Run dir runs/RUN152 local only (large, excluded from ZIP,
regenerable from config152.yaml + pack152e.tcl + packed151.odb).
