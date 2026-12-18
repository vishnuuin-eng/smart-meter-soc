# PPA — soc_full + relay (milestone 5u, 2026-12-18)

GF180MCU synthesis (yosys + dfflibmap + abc, gf180mcu_fd_sc_mcu7t5v0
tt 25C 1.80V liberty; memories blackbox macros). Script:
synth/synth_soc_full_relay.sh; logs soc_full_relay_gf180.log,
relay_gf180.log.

| Block | Cells | Area (mm2) |
|---|---|---|
| soc_full (5u, +relay) | 31,511 | 0.860 |
| soc_full (5t, +LCD) | 30,994 | 0.847 |
| relay alone | 516 | 0.0145 |

Delta for the relay peripheral: +517 cells / +0.013 mm2 (+1.7% cells,
+1.6% area). The relay itself is mostly the 14-bit 1 kHz tick divider
and 8-bit ms counters; one shared tick times pulse, arm window,
zero-cross timeout and cooldown.

Power: no dynamic estimate yet (no STA/PnR). The block toggles at
1 kHz tick rate and only drives coils for ~50 ms per operation;
latching relay = zero holding power (vs ~0.4 W for a non-latching
relay held by the meter supply). Idle leakage is the only standing
cost. Performance: command-to-pulse latency is zero-cross bound
(<=10 ms at 50 Hz), pulse width guaranteed >= PULSE_MS (default
50 ms), cooldown 200 ms anti-chatter.

Firmware: main image 3,348 B text (+100 B relay init/ISR over 5t),
81.7% of the 4 KB ROM. Next PPA items: digital counter enable for
the modulator (~100 uA), buffered Vcm, GF180 PnR for post-layout PPA.
