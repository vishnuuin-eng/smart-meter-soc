# Mission144 — area hunt inside 3.3mm die for digital DRT
2026-12-29. No push, production HOLD, AFE not closed, 0 fully qualified.
DRT NOT rerun, NOT closed (M143: 2032 viol stalled at density 0.560).

## Baseline [M]
Placed cell 1.271580mm2, free 2.274085mm2, GPL min density 0.560.
Need +0.269mm2 free for 0.50, +0.552mm2 for 0.45 (area144.py).

## Levers ranked (free recovered / density after / risk / effort)
1. Analog obstruction split to real zones: +0.158mm2 -> 0.523.
   Envelope voids: above stack 393x190=0.075 (35um guard over
   LDO/CLK/BIAS/POR top), above channels 1037x80=0.083 (16um over
   channel top). East strip 194x810=0.157 already free in PnR.
   Risk med: digital next to CLK/analog, guard/substrate owed.
   Effort low (config). IMPLEMENTED below.
2. Core inset reclaim E+N 30um: +0.152 -> 0.524. Risk high:
   DRT-0218 guide disconnects (why inset exists), manual PDN ring
   coords in pdn_cfg143.tcl break. Full perimeter +0.308 -> 0.492.
3. BG wide-short 1050x680 (env 2515x714): +0.106 -> 0.534.
   Risk/effort high: BG redraw + matching/PEX requal. BG is
   881x810=0.714mm2 and sets strip height; channels need 714.
4. eFuse 128x8 (464x366=0.170) -> 32x8 (223x366=0.081):
   +0.088 -> 0.538. NOT safe: 256b only; 2x256b hash slots +
   rollback + revocation need 1024b class (M075). Owner/security.
   Moving reserve within north/east frees 0.
5. Logic cut: synth stdcell 0.989mm2 (stat.rpt minus pads),
   placed 1.272 (repair/CTS/hold inflation +28%). Standalone
   module synth [M]: soc_top 0.166, cpu_rv32imc 0.136,
   metrology_v4 0.114, aes128 0.042, meter_post_serial 0.038,
   boot_loader 0.023, trng 0.014, cic 0.013, rtc 0.012, lcd 0.012,
   uart 0.011, spi 0.006 (overlapping hierarchy, not additive).
   5% synth cut = -0.049 cell -> 0.537; 10% -> 0.516. AES/TRNG
   are DLMS/security, cut = owner call. Repair buffers 3517:
   fanout 20->40 est -0.025 cell -> 0.548 (implemented, see below).
6. SRAM gaps: bbox waste 0.137 (col gaps 0.064 + row gap 0.075).
   Row 40->24: +0.030 -> 0.552, PDN M5 channel strap redo.
   Col 12->4: +0.043 -> 0.549, PDN channel straps centred in
   12um channels break; DRT in channels = 0 viol (M143), widening
   or narrowing is not the DRT lever. No SYMMETRY in SRAM LEF:
   mirrored rows not declared legal.
7. A137 (BG centre): +0.041 -> 0.549, LDO far from AFE.
8. PDN/channel waste: east trap obstruction already in 143b;
   PDN straps are routing, not placement area. Spill east strip
   already placeable and used (2471 cells SE, M143).

Combos [E]: split+fanout 0.513; +A137 0.504; +A137+SRAMrow
0.498; split+fanout+coreE+N 0.483; split+fanout+BGwide 0.491.

## Implemented variant RUN144 [M]
config144.yaml = 143b + obstruction split (FP/PDN/M2/M3) +
MAX_FANOUT 40. LibreLane chip flow to GlobalRouting (resumed
from CTS after runtime restart; density from GPL step26).
- Free area 2.274 -> 2.424mm2 (+0.150 measured)
- Placed cell area 1.272 -> 1.318mm2 (+0.046: fanout40 did NOT
  cut repair area in this run; cell inflation ate part of gain)
- GPL min feasible density 0.560 -> 0.530
- GRT congestion 0 (143b) -> 274 total (M2 145/M3 27/M4 93/M5 9),
  wirelength 4.551M -> 4.700M um. WORSE: cells in analog voids
  funnel M2/M3 through void mouths. Density gain is real but
  locality cost is real too; DRT effect unknown, not claimed.
Verdict: split alone is not a clean win. Restrict void cells to
slow/interface logic (placement region for trim/clock/LCD) or
pair split with A137/SRAM-row/core-reclaim to reach <=0.50,
then bounded DRT A/B iter0 vs 4292 headline (143b) decides.

## Recommendation
Next: (1) region-restricted void placement + A137 check,
(2) SRAM row-gap 24 with PDN strap redo, (3) only then core
inset E+N with PDN ring rework. BG wide-short is the big
analog lever but redraw-class. eFuse shrink rejected on bits.
