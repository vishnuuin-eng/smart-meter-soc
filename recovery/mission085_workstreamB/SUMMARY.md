# Mission 085 Workstream B — 5 KB resident + 3 KB overlay partitioned production firmware

Verdict: **CONDITIONAL_PASS (link/partition + limited host equivalence)**. An actual partitioned candidate links: resident **4,606 B** fits the 5,120 B hard bound and the 4,608 B 10%-reserve bound by **2 B** [M]; 15 leaf overlay slots each fit the 3,072 B window [M]. No auth/metering/safety feature was removed to fit. Production firmware was not changed and nothing was pushed. This is not production adoption, secure-boot qualification, RTL/full-chip qualification, or DLMS deadline compliance.

Labels: [M] measured from linked ELF/BIN/log, [E] estimate/model, [U] unverified/open.

## Commands and exit codes

- `bash build085.sh > evidence/build085_log.txt 2>&1` — exit **0** [M]. Toolchain pinned in script to clang 23.1.8; flags include `--target=riscv32 -march=rv32imc_zicsr -mabi=ilp32 -Oz -flto -fno-jump-tables -ffunction-sections -fdata-sections --gc-sections`, freestanding/no stdlib/no startfiles, `DLMS_CRYPTO_HW_AES`, and resident `PF_INIT_IN_OVERLAY`/`PF_APPEND_IN_OVERLAY`.
- `bash tests/build_host.sh > evidence/host_compare_log.txt 2>&1` — exit **0** [M].
- Production baseline rebuild was byte-identical to production [M]: `soc_fw.bin` 14,718 B, SHA-256 `03362eb72fa2e02f0d89aaafdc033c3d1b4ece633300530e0f3289202012d17e`; `soc_fw.elf` SHA-256 `82afc21c81f2a4fb43bba806e9e14d02b98706b5b470e5edb4f348d4234b39b6`.

## Resident placement [M]

| Region | Address/size | Result |
|---|---:|---|
| `.text.hot` | `0x0000`, 2,594 B (`0xa22`) | bank0, below `0x1000` |
| `.rodata` | `0x0a22`, 0 B | no resident rodata/srodata payload |
| cold `.text` | `0x0a22`, 2,012 B (`0x7dc`) | ends `0x11fe` |
| `.data` | 0 B | none |
| resident BIN | **4,606 B** | hard slack 514 B; reserve slack **2 B** |
| mailbox | `0x4000`, 132 B | retained |
| `.bss` | `0x4088`, 2,104 B, ends `0x48c0` | retained state |
| stack | top `0x5000` | **1,856 B** headroom above BSS |

Guards from the final build log [M]:

- `BANK0 CHECK PASS hot_end=0xa22 main=0xa44`, exit 0.
- `CALLGRAPH BANK0 CHECK PASS (10 functions reachable, all < 0x1000, indirect sites allowlisted=1)`, exit 0. Roots are `trap_entry` and `overlay2_call`; the one allowlisted indirect transfer is the verified overlay-entry tail jump into `0x1400..0x1fff`.
- `RODATA BANK0 CHECK PASS (no .rodata in bank1 resident region)`, exit 0.
- ISR residency: `metrology_window_isr` at `0x018a`, `trap_entry` at `0x0060`, `overlay2_call` at `0x074c`, all bank0 [M].
- Resident and every final slot ELF have no undefined symbols; every slot `overlay_entry` is at `0x1400` [M] (`evidence/entries_undef.txt`).
- Overlay linker asserts payload ≤3,072 B, `.data == 0`, `.bss == 0`; `.srodata`/`.rodata` are placed inside the slot `.text` window [M].

The 2 B reserve margin is a real fragility: any resident growth, compiler change, or ABI addition can break the reserve even though 514 B remains to the hard 5 KB bound.

## Overlay slots [M]

| Slot | BIN B | Slack to 3,072 B | Role |
|---|---:|---:|---|
| FRAME | 1,042 | 2,030 | HDLC parse/FCS/HCS/LLC/U/RLRQ/framing/glo framing |
| GET | 1,976 | 1,096 | plain GET, GET-one, with-list scan |
| PROFILE | 2,628 | 444 | profile/block orchestration state machine |
| BLK_PARSE | 970 | 2,102 | range descriptor parse |
| BLK_COUNT | 1,520 | 1,552 | profile count/scan setup |
| BLK_FETCH | 1,606 | 1,466 | fetch/scan-init |
| BLK_LAST4 | 1,646 | 1,426 | truncated last entries |
| BLK_ENCODE | 676 | 2,396 | datablock/entry encode |
| ASSOC | 2,446 | 626 | AARQ/AARE/HLS RNG |
| CRYPTO | 2,636 | 436 | ACTION HLS, glo decipher/cipher |
| SET | 960 | 2,112 | production SET + LCD payload |
| SEC | 2,476 | 596 | sec init/persist/reseed, assoc fill/mailbox |
| PF | 2,206 | 866 | profile-flash init/append/flush |
| STATE | 2,658 | 414 | meter-state load/prepare/save |
| BOOT | 570 | 2,502 | early init/JEDEC check, relay/IRQ enable |

Leaf-slot rule: slots never call other slots. Resident code orchestrates multi-slot sequences and stages APDU/block state in resident BSS through `ctx085_t`. This avoids returning into overwritten overlay code. SPI code is duplicated into flash-using slots and each entry reinitializes `o.ops` to its own copy; those function pointers are valid only while that slot is loaded and resident code must not dereference them.

Important partition findings [M]: naive combined GET/profile/block was 6,092 B (3,020 B over one slot), so GET, PROFILE, and five block phases were split. Combined ASSOC/crypto also overflowed, so ASSOC and CRYPTO were split. Earlier resident iterations were 5,848 B and 5,630 B; FRAME/BOOT slots plus cadence/mailbox placement brought the final resident to 4,606 B without weakening linker asserts.

## Functional evidence and limits

Host comparison [M] (`tests/host_compare.c`, `evidence/host_compare_log.txt`) ran production `dlms_hdlc_feed` and candidate resident dispatch with in-process leaf-slot simulation over identical state/frames. All 12 steps matched byte-for-byte, including response length, HDLC sequence state, association state, and block-next state:

SNRM, AARQ no-auth, GET energy, GET clock, GET profile entries-in-use, GET profile buffer/block, GET-next error, mixed with-list profile, SET capture period, RLRQ, bad-FCS drop, and gated GET after RLRQ. Slot calls observed: GET 5, ASSOC 1, SET 1, PROFILE 8, BLK_COUNT 1, BLK_FETCH 1, BLK_LAST4 1, BLK_ENCODE 2, FRAME 20.

Limits [U]: host test does not execute RISC-V slot loading, HW verify assist, SPI/MMIO slots, BOOT/PF/STATE/SEC flash paths, HLS mechanisms beyond the tested no-auth AARQ, glo-GET end-to-end, selective-access range/entry matrix, persistence/replay, or RTL simulation. BLK phase slots were simulated through production direct block dispatch in the host harness, although the phase code itself is production `dlms_block.c`. Therefore functional qualification remains open.

Known candidate behavior changes/risks [U]:

- No-flash/BOOT-unavailable degradation is fail-closed for association/comms while metering fallback remains resident. This differs from production no-flash legacy public association behavior and needs owner/product disposition before adoption.
- FRAME and BOOT are single-point degradation slots for comms/boot convenience; metering ISR remains resident, and BOOT IRQ has a resident relay/IRQ fallback.
- PROFILE selective descriptor length handling relies on block-parse revalidation rather than exact production `desc_len` structural validation in every path; this divergence needs targeted selective-access tests.
- OTP/key provisioning, anti-rollback, secure boot, provisioning layout, and DLMS response deadline remain open. Do not claim secure boot or deadline compliance.

## Overlay dependency and latency estimate [E]

Model from Mission 069: **846 cycles per 16 B block** at 10 MHz = **84.6 µs/block**, excluding execution time and any unmodelled header/tag overhead. Reload is assumed whenever the slot changes; consecutive calls to the same loaded slot are cached. Full arithmetic is in `evidence/latency_stack.txt`.

| Operation | Load sequence | Estimated load latency |
|---|---|---:|
| Plain GET | FRAME→GET→FRAME | **21.66 ms** |
| AARQ | FRAME→ASSOC→FRAME | **24.11 ms** |
| ACTION | FRAME→CRYPTO→FRAME | **25.13 ms** |
| SET | FRAME→SET→FRAME | **16.24 ms** |
| glo plain GET | FRAME→CRYPTO→GET→CRYPTO→FRAME | **49.58 ms** |
| Profile datablock, legitimate estimate | FRAME→PROFILE→parse/count/fetch/encode stages→FRAME, 15 loads | **146.44 ms** |
| Profile resident-bound worst case | FRAME→PROFILE + 128×(phase→PROFILE) + FRAME, 259 loads | **2,927.24 ms** |
| glo profile resident-bound worst case | 261 loads | **2,955.16 ms** |
| Boot, flash-ok estimate | BOOT→PF→STATE→SEC→SET→BOOT | **50.08 ms** |

The 128-phase resident bound is a fail-closed safety bound, not an expected legitimate sequence; exceeding it drops the frame. Nevertheless, worst-case latency is dominated by repeated PROFILE/phase reloads and must be checked against the actual DLMS/client deadline, which is currently unknown [U]. ISR/UART ring activity remains bank0 during loads, but main-loop DLMS processing stalls while slots load/execute.

## Stack [M]/[U]

Measured dmem layout gives 1,856 B between BSS end (`0x48c0`) and stack top (`0x5000`), above the linker’s 512 B minimum. Deepest chains include resident dispatch → slot entry → production DLMS/crypto/profile functions, with metrology ISR nesting possible above main/slot execution. A formal worst-case stack proof (per-function frame audit + ISR nesting + fault path) was not completed [U]; do not treat headroom alone as stack qualification.

## Hashes

SHA-256 hashes for resident/slot BIN+ELF, build script, linker scripts, ABI header, and host test are in `evidence/hashes.txt`. Key values [M]:

- `build/resident.bin`: `0684ebec90872dfa6298b31d46a5697d18d86c5aaa0f8663425729fd4af7a30d`
- `build/resident.elf`: `9845c170f28c5e38ff2a8812929f61bd357e26aec93e20128b75973586df4dbe`

## Next gates before any adoption

1. Targeted host/RTL tests for glo-GET, HLS ACTION/AARQ mechanisms, selective access, profile block continuation, sec persist/replay, PF/STATE/BOOT flash paths, and slot-unavailable degradation.
2. Formal stack-depth audit and DLMS deadline check using measured assist timing.
3. Decide no-flash fail-closed behavior and provisioning/OTP/anti-rollback design.
4. Create resident margin beyond 2 B or explicitly accept born-full reserve risk.
5. Production adoption/freeze/tapeout remain owner-gated; production HOLD unchanged.
