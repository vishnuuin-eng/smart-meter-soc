# Mission130 LDO layout bottom-up
No push, production HOLD, AFE not closed, 0 fully qualified.
Base: Mission108 candidate (Cc6p Rz100k cmpa1/cmpb1 pullm32 Xpd W1/L5,
prem100 passm200 bufm32, divider 41 unit ppolyf_u W1 L135.229).
Excluded external: bias049, Ibuf 200u ideal (gp port), Cpre/Cout/bleeder.

## Layout [M]
423.6x919.8um = 389,627um2, AR0.46 tall. True fingering/shared diffusion,
ABBA error pair/fold, pass 4 rows x50 fingers, precharge 2x(2 rows x50),
unit MIM caps east (Cc6p Cff10p Cfb6p Cgpre5p), divider R1/R2 columns,
attenuator + Rgpd/Rcpu 3.3Mohm ppolyf_u serpentines.
Area driver: mega/attenuator resistors (RES+RES2+RES3 = 539um of height).
Real size breaks Mission117 LDO envelope (280x250=70k) by 5.6x;
bottom-up floorplan must use 389.6k or redesign mega resistors
(MOS pseudo-resistor / high-sheet) - schematic change, owner call.

## Verification [M]
- Foundry DRC variant D: geometry 0, 18 density/fill only
  (DCF.1a x10, DCF.1b, M1-M5.4, MT.3, PL.8).
- LVS deep 5LM: Netlists don't match - retained. Extracted devices/
  resistors/caps match augmented counts and nets topology; cap
  aggregation suspected. Not claimed pass.
- Magic PEX: segfault on GDS (retained, cf Mission119 AUX).
- PEX-est sim [E lumped caps ga0.5p gpass2p gpre1p out5p fb0.2p]:
  anchor exact vs Mission108 (tt27 PSRRmin 35.82, ss105 34.46,
  ff-40 43.15dB, vout 2.4921-2.4928V); pexest 35.43/34.04/42.14dB,
  vout unchanged. No signoff RC/MC/noise post-layout.

Retained: density fill, LVS cap match, Magic PEX, bulk body/gp dynamic
wells, inrush 58.9mA board limit, brownout/latch MC post-layout.
Next bottom-up: POR/bias/clockgen, then floorplan from real sizes.
