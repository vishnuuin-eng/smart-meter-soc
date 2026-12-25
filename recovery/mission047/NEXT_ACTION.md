# Next action after Mission047C
1. (schematic, unblocks 4 blockers) Trim MC rerun restored LSB~75uV ff/ss
   on PSRR candidate — gates CHOP-COLD, OFFSET-MC, PSRR-FCHOP; synthesis
   agent already refuses ranking until this metric exists.
2. (owner) ADC input-type freeze: SC (buffer LPF, +area/power) vs CT —
   gates ADC-KICKBACK, ADC-20MV, PGA-RIPPLE, AFE-AREA restate incl LPF.
3. (physical) Freeze aux schematic -> route aux -> LVS; RC-PEX path.
4. (knowledge) First external holdout: run discovery on next real failure
   signature before reading checkpoint; record hit/miss as holdout evidence
   toward first VERIFIED record. Reserved unchanged: POR42, foundry send,
   adoption, freeze, spec change.
