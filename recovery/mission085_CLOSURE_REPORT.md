# Mission 085 Closure Report — GF180 Smart-Meter SoC Next Phase
Status: CONDITIONAL_PASS evidence, production HOLD, NOT tapeout-ready. No push/merge/production change; REQUIRE_MANIFEST unchanged off. Parallel 3ch AFE, 8KB imem, 3.3x3.3mm preserved; 5+3 provisional.

## A Secure boot — handshake VERIFIED, target benchmark BLOCKED, selection NOT_QUALIFIED
Mission080 failure reproduced (ld_valid level: 8 cases 3 errors, old overlay accepted); Mission081 fix verified loader+gate 8/8, gate 28/28. Host OpenSSL benchmark only (Ed25519 212-1756us, ECDSA P-256 116-695us x86_64, high variance, not transferable). No qemu-riscv32, no vendored Monocypher/micro-ecc/mbedTLS source; RV32 cross-compile failed missing headers. Reported estimates: Ed25519 2-3M cycles ~200-300ms@10MHz, ECDSA ~7.6M ~760ms+; neither fits 5+3 partitions at reported sizes — ROM-resident verify likely. Owner gate: approve pinned source vendoring (Monocypher+micro-ecc) or qemu install. A/B manifest/full-set/arbiter RTL not yet implemented (design Missions082-084 only).

## B Firmware — CONDITIONAL_PASS, real partitioned candidate links
Resident 4,606B (514B slack to 5,120; only 2B to 4,608 reserve — born-full fragile), hot 2,594B, rodata/data 0, bss 2,104B, stack headroom 1,856B. Guards bank0/callgraph/rodata PASS. 15 overlay slots all fit 3,072B (570-2,658B); naive combined slot 6,092B split into phases. Host DLMS comparison 12/12 byte-identical. Latency est GET 21.7ms, glo GET 49.6ms, profile worst resident-bound 2,927ms; DLMS deadline unknown, compliance not claimed. Not full qualification: RISC-V slot loading/HW verify/SPI paths/HLS/selective-access/RTL sim unverified. Production baseline byte-identical 14,718B sha256 03362eb7...

## C Analog — FAILs retained, no block closed
234 ngspice decks. OTA follower f1 noise ss105 base 11.076 -> inW4 6.048 -> inW8 4.935 uVrms; MC offset sigma 425->228->176uV. inW8 rejected for PGA (ff-40 err -2.32%, asym 4.18%, ripple 126.9mVpp); inW4 PGA gain improves but asym/ripple worsen, THD unmeasured. Unity-gain peaking 11.7-26.5dB all variants. 20mV SNDR FAIL retained; chopping must leave <=13.1% (inW4) residual vs 0.795uVrms budget — chopped tran-noise NOT_RUN. Drawn layout rerun is mux-CGA chain only (DRC density 13 / frame+fill 0, LVS match); no drawn parallel AFE exists. BG MC untouched.

## D Physical — analysis only, DRT convergence unproven
Iter0 10,588 -> iter1 3,456 -> iter2 3,183@60% killed. 97.3% iter1 violations Metal2 despite GRT congestion 3; diffuse 2,425 nets, not macro pin-access; north strip densest. SRAM PDN historically proven, pdn_cfg identical, not re-proven on 12-macro run. Isolation pad-segment only, no guard ring/analog grid, M4/M5 crosses keepout, 0um lateral margin. Keepout +18.2% vs baseline estimate before guard/decap. Next: M2-relief GRT A/B iter0 (~18min) decisive.

## Blockers / owner gates
Signature source vendoring; DLMS+ISR deadlines; foundry OTP qualification; licensed IS16444/15959+tender; independent security/ROM review; resident 2B reserve disposition; no-flash fail-closed disposition.
## Next highest-value
1 Vendor pinned crypto + target benchmark. 2 Chopped tran-noise vs residual gate inW4. 3 M2-relief routing A/B. 4 RISC-V slot-load RTL sim of partitioned FW. 5 Draw inW4 OTA + parallel channel.
