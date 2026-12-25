# Closure dashboard — Mission047C (generated, do not hand-edit)

Production: **HOLD** · blockers 19 · open 17 · retired 2

| status | count |
|---|---|
| BLOCKED | 2 |
| CONDITIONAL | 8 |
| FAIL | 7 |
| RETIRED | 2 |

| id | sev | status | criterion | measured | next |
|---|---|---|---|---|---|
| SM-P0-ADC-20MV | P0 | CONDITIONAL | SNDR>=85dB @20mVpk (provisional spec) | PGAx8+LPF50k est 86.9dB ss105 (046, estimate not tran-noise); SC canceller 85.8; unqualified | ADC input-type freeze; PGA re-qual on PSRR core; tran-noise |
| SM-P0-FLICKER | P0 | FAIL | SNDR>=85dB fnoicor=1 | 78.5-78.7dB unchopped retained; chopped closure estimate only, CHOPPED_NOISE_BLOCKED history | foundry fnoicor disposition (reserved send); sampled chopped-noise proof |
| SM-P0-CHOP-COLD | P0 | CONDITIONAL | SC/D err<=500uV all corners incl cold | Core trim MC PASS screens 100-344uV; PSRR candidate ff FAIL 542+clip (046) | trim MC rerun restored LSB~75uV ff/ss |
| SM-P0-AFE-AREA | P0 | FAIL | AFE fits restated keepout incl all aux | OTA 18.7k um2 excl bias-R/Cnb; shared passives 3.3-4.9k/chip; LPF +2.8k/ch not in keepout | area restate incl LPF/shared passives or overlay proof |
| SM-P0-ROUTING | P0 | FAIL | Digital DRT 0 violations | 259 iter4 preserved; freeze unsigned; unchanged 031-046 (OTA focus) | RTL freeze decision (reserved) then routing closure |
| SM-P0-FOUNDRY-DRC | P0 | RETIRED | KLayout foundry deck completes | KLayout 0.30.14 runs deck; fill DRC0, core density-only violations remain tracked under aux layout | none (density items in SM-P1-AUX-LAYOUT) |
| SM-P1-POR | P1 | FAIL | raw nb overshoot<=50mV / bias_valid gating | 332-407mV retained; Cpg screen prelim; POR42 execution reserved, owner fills open | owner fills + POR42 approval (reserved) |
| SM-P1-FW-MEM | P1 | CONDITIONAL | FW+authz in 16KB >=10% reserve | 14718B base; overlay 14708B isolated PASS; integrated 16016B reserve FAIL (012) | overlay slot allocation owner decision |
| SM-P1-SECURITY | P1 | FAIL | authenticated boot/overlay | CRC32 prototype only | ROM RoT plan within reserve |
| SM-P1-METROLOGY | P1 | CONDITIONAL | Class1 IS16444 (licensed limits TBD) | R-EN worst 0.387% vs proposed 0.5%; phase cal mandatory (K46-3) | licensed standards; end-to-end chain; phase-cal design |
| SM-P1-OFFSET-MC | P1 | CONDITIONAL | offset/D MC screen <=500uV, yield stated | n=11 screens PASS core, FAIL ff PSRR candidate; n=11 is not yield; PGA sigma_in 144-161uV cal mandatory | restored-LSB MC + SAR cal measurement path |
| SM-P2-STANDARDS | P2 | BLOCKED | numeric IS/IEC limits | TBD licensed texts | owner procurement |
| SM-P1-PSRR-FCHOP | P1 | CONDITIONAL | PSRR@fchop>=60dB PM>=35 all ss | candidate 60.1 ss105/61.4 ss-40 PM42.4/36.3 thin margin; D cost -1107uV | trim MC rerun on candidate (see CHOP-COLD) |
| SM-P1-PGA-RIPPLE | P1 | CONDITIONAL | PGA ripple/offset/dynamic gain qualified | LPF50k ripple 0.31-0.37mVpp; dynamic gain -4% ff-40 cal residual <=0.91%; offset cal mandatory | LPF R TC/process spread; MOS-cap qual @105C; gain-cal design |
| SM-P0-ADC-KICKBACK | P0 | FAIL | ADC sampling does not collapse PGA/LPF gain | Cs0.5p R400k gain -7.89->-6.78, shift +23mV; LPF/SC-ADC exclusive w/o buffer | ADC input-type freeze; buffer or CT input design |
| SM-P1-AUX-LAYOUT | P1 | FAIL | aux/chop/trim/bias layout DRC0+LVS PASS routed | aux drawn 18.69k DRC 7 density-only; LVS aux FAIL unrouted/no frozen aux schematic | freeze aux schematic, route, LVS |
| SM-P1-RC-PEX | P1 | BLOCKED | RC PEX + post-layout sim | Magic extresist blocked; cap-only PEX only; analytic R 33-49ohm negligible [E] | RC extraction path (KLayout/other) + post-layout decks |
| SM-P1-CM-RANGE | P1 | RETIRED | CM range disposition | owner freeze CM<=1.70V keep PMOS (044); 2.05V excluded, NMOS redesign only if hard requirement returns | none unless spec changes (reserved) |
| SM-P1-SAR-CAL | P1 | CONDITIONAL | SAR offset cal implemented end-to-end | sar_cal.py analytic PASS; no RTL/FSM, no D-sign measurement deck | measurement deck + RTL FSM + refresh policy |

Retired = evidence named in register; CONDITIONAL = estimate/screen only, not qualified; FAIL/BLOCKED retained, never deleted.
