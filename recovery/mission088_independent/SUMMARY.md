# Mission 088 independent — firmware slot-load regression + routing A75 status

2026-12-25. Independent child, no analog diversion, no push, production
unchanged/HOLD. Read `mission087_firmware/SUMMARY.md`,
`mission087_routing/SUMMARY.md`, `mission087_SUMMARY.md`.
Labels: [M] measured here, [V] verified from preserved artifacts,
[U] unverified / not rerun.

## Verdict

- Firmware slot-load: **regression PASS [M]** for the two cheap modes rerun
  (mode0 boot + mode3 wrong-ABI guard), bit-identical timing/mailbox to
  Mission087. Modes 1/2 and the other 3 guards were **not** rerun [U here];
  their preserved logs were read only.
- Routing A75: **status verified from artifacts [V], DRT not rerun**
  (needs the ~75–90 min uncontended window Mission087 estimated; >20 min
  bound for this child). Iter0 final 6,694 and iter1 partial 4,244 @70%
  reproduce exactly from `logs/A75.log`. Convergence still **NOT claimed /
  unproven**; production routing config still not applied.

## Firmware rerun [M]

Setup note: `/tmp/ivl` was gone (VM reboot) and iverilog not installed.
Re-fetched the same `iverilog_12.0-2build2_amd64.deb` via
`apt-get download iverilog`, extracted to `/tmp/ivl`, used the existing
preserved `build/tb_m087.vvp` + `build/flash_*.hex` via
`mission087_firmware/scripts/run087.sh` (no rebuild, no source edits).

| run | command | wall | result |
|---|---|---|---|
| guard wrong-ABI | `run087.sh 3 build/flash_wrongabi_pf.hex evidence/rerun_guard_wrongabi_pf.log` | 79 s | `TB_M087 MODE=3 PASS cyc=1617014`, exit 0 |
| boot | `run087.sh 0 build/flash_normal.hex evidence/rerun_mode0_boot.log` | 320 s contended (80.7 s user) | `TB_M087 MODE=0 PASS cyc=2016174`, exit 0 |

- Wrong-ABI log is **byte-identical** to Mission087
  `evidence/guard_wrongabi_pf.log` (same SHA-256, below): PF rejected,
  `mb[27]=3` (PF_STAT), remaining slots load, WFI pc=0xa80, loads=6,
  rd=100, pp=0, se=0, fault=0.
- Mode0: identical cycle counts, mailbox, loads=6, pc_max=0x1e52,
  rd=229, pp=2, se=1, jedec=1, boot WFI @2,016,174 cyc = 201.6 ms @10 MHz.
  Only diff vs Mission087 mode0 log (`evidence/mode0_diff.txt`): slot
  **labels**. Original log printed `x,9,5,6,4,3` at
  255724/289348/689192/1769752/1927243/1984010; rerun prints the correct
  `9,5,6,4,3,9` at the same timestamps (matching modes 1/2). This is a
  TB monitor sampling race on `ovl_slot_addr` vs `assist_busy` edge in
  `tb_m087.v`, not an FW/RTL difference — timestamps/mailbox unchanged.
  Fix if reused: sample slot on `assist_busy` rising with NBA/delay, or
  log slot at load completion.
- Assertion-strength caveat [V, TB source read]: mode0/mode3 automatic
  PASS checks only `cpu_fault==0` (bothbad expected-FAIL is by-eye);
  mailbox/load sequence are eye-checked from the dump. Mode2 auto-checks
  only `MB_UART_COUNT=54`; mode1 has the strongest checks. Rerun therefore
  proves determinism/reproducibility, not stronger coverage than M087.
- Still unverified (unchanged from M087): modes 1/2 + corrupt/fallback/
  bothbad guards not rerun here; GET/PROFILE/CRYPTO etc. slots,
  provisioned-sec/TRNG reseed, metrology samples, SRAM-macro timing,
  OTP/anti-rollback, assoc no-auth-despite-SEC_STAT=2 policy question,
  production `fw/main.c` IRQ-fallthrough defect (candidate-only fix).

Production/resident hashes re-verified [M]:
- `meter/fw/soc_fw.bin` 14,718 B
  `03362eb72fa2e02f0d89aaafdc033c3d1b4ece633300530e0f3289202012d17e`
  (matches M087 `03362eb7…d17e`; production untouched)
- `mission086_firmware/build/resident.bin` 4,456 B
  `971890a0a0c958cba233cf6954873437baaa0c63fc9d38c6e51f3ef156110b17`

## Routing A75 verification [V] — no DRT rerun

Re-parsed `mission087_routing/logs/A75.log` by importing `parse.py:parse`
(not running it as a script — its `__main__` only handles
baseline/A/B/C and would overwrite `results.json`). Output saved as
`evidence/a75_reparse.json`. All headline numbers match
`results.json`/`SUMMARY.md` exactly:

- GRT: congestion total 3 (M2 2 + M3 1), M2 demand 67,347,
  M4 demand 163,422, WL 4,951,909 µm, vias 410,645.
- DRT iter0 trajectory 0/0/1166/1166/1166/2500/2500/3563/3563/4833
  @10–100%, **final 6,694** (= −36.8% vs baseline 10,588, arithmetic
  rechecked), elapsed 35:30 / cpu 22:58, peak 1,921.87 MB.
  Violations by layer: M2 5,143 (76.8%), M3 1,128, M4 277, rest
  M1/vias/M5; largest M2 spacing 2,337, M2 short 1,870.
  DRT WL 3,858,666 µm, vias 325,207.
- DRT iter1 partial: 6,694 → 5,594 @30–50% → **4,244 @60–70%**, log
  ends there (cap-kill, `A75_run.meta`: start
  2026-12-25T16:07:23Z, exit=124, end 17:02:23Z = 55 min cap).
  Iter1 final / iter2: NOT_RUN. 4,244 @70% remains above baseline
  iter1 final 3,456 — no iter1 superiority or convergence claim.
- Input ODB still present, 50 MB, SHA-256
  `23733881675fb14cd2f0e8cc840b0fd8865430aebf3d3b3780c76d1a1e15ff68`
  (prefix matches M087 `23733881675fb14c`).
- `logs/A75/` is empty (after_grt.guide pruned, regenerable, as stated);
  no routed ODB/DRC report was preserved from the cap-killed run, so
  iter1 cannot be resumed from artifacts — next run restarts A75
  iter0–2 from the same ODB in a ~75–90 min uncontended window
  (M087 estimate [E]), then A ordering, C, STA/DRC/LVS. Not run here
  per the ≤20 min DRT bound.

## Hashes (SHA-256)

```
7658be6849c11eb9eecd8e585e484b08b2c952610613ac035ca50108ddf4d8a9  mission087_firmware/SUMMARY.md
41cddd02180b55e14cda3492f3ea731431b3aa16fab69290a8dcf1f3035d5b95  mission087_routing/SUMMARY.md
a6e8125ad980dff2280d53d56917b0feedff569c534abcb93bc116c30a5b7b26  mission087_routing/logs/A75.log
09af32f20d61852e7634d00f1fe483f0f0a35425beb01df63f48b85685bfdb78  mission087_routing/results.json
3eaa32491c8fc8c41d3268072659143764f0e5be4b40bca02d5938d2780c9d8f  mission087_routing/logs/A75_run.meta
50c960fd2bb3fdda53d5fa95a296709cdb054a51bdd2d955f8feba6011606d05  mission087_routing/run_variant.tcl
11e4e582ff70171a557e5e72b951a10fba6464a7fa39a32c329113de5842f978  mission087_routing/parse.py
9880768b3fd6476fe54923667d77690fe087b35c8d8aa960f2b6f46807f86463  mission087_firmware/tb/tb_m087.v
f43b9d838c46815428c1bc72c9989be1fe17053f836bad4e6031f75613829a8e  mission087_firmware/scripts/run087.sh
5f8757d50b4e90be61f3c845502890d859efc46dd627c554d0592088be254d54  mission087_firmware/build/tb_m087.vvp
ffb036e2c414924e2801415dac475d913fcef73bbadcbfe54129bfc010543139  mission087_firmware/build/flash_normal.hex
bd23b7d19f9c661310878ab0b44ecb12109e8d36034b84a04ebe7ac0a784684c  mission087_firmware/build/flash_wrongabi_pf.hex
8e9f97ff1c143038baa017ff72891e2f131d05afa8af0e68d41e10372204ef4d  mission087_firmware/evidence/mode0_boot.log
c3e41781342a51284c0853b58598d027745e7cc60f69f07483a16482ef3f1a23  mission087_firmware/evidence/guard_wrongabi_pf.log
0a98c6b50c54c13c9352201e91046fec486194cc57573be60df5918e9e5363e0  mission088_independent/evidence/rerun_mode0_boot.log
c3e41781342a51284c0853b58598d027745e7cc60f69f07483a16482ef3f1a23  mission088_independent/evidence/rerun_guard_wrongabi_pf.log
9ee1f5ca8bc9d51d127d73aa1dabf242f1d0eb6b34e7cf62c892c4594015fe8c  mission088_independent/evidence/a75_reparse.json
```

## Files / next

`mission088_independent/SUMMARY.md` (this),
`evidence/rerun_mode0_boot.log`, `evidence/rerun_guard_wrongabi_pf.log`,
`evidence/mode0_diff.txt`, `evidence/a75_reparse.json`.
No push, production unchanged/HOLD, analog untouched.
Next (parent-owned): A75 iter0–2 long window; optionally rerun
firmware modes 1/2 (~4.3M/3.5M cyc) + remaining guards, and harden
TB auto-checks (mailbox/load-order assertions, slot-label race).
