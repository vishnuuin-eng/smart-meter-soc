# AEIC rules Mission044 (PARTIAL, not VERIFIED)
R44-1 CT cap-feedback chopped PGA charge-pumping: floating inn/Cf + chop injection collapses DC; require DC servo feasibility (gm/Cint) check before architecture pick. Counterexample: resistive feedback + Cmid stabilises.
R44-2 BW limiting mandatory for sampled-noise SNDR20: no-LPF hot FAIL 83dB vs LPF50k 87.6 est; always report LPF/no-LPF pair.
R44-3 PSRR@fchop is loop-gain limited, bias-RC filtering falsified (54.5->53.6dB, D breaks); diagnose core-only before bias filtering.
R44-4 Hot-cal vs room-cal trim transfer: hot better hot, ss cold worse (327 vs 166uV); cal temperature is a design variable, report both.
R44-5 Keepout restatement honesty: drawn aux fits 18.7k only excluding bias-R/Cnb; list excluded blocks with area, never absorb silently.
