# Mission153 slice B — RTL candidate audit (NE logic)

Audit/synthesis only. No RTL adopted, nothing pushed. Focus corrected by
Audit A: NE = meter 261k µm² (58.7%), droop 60.7k, CIC 73.9k = 89% of NE
(~444.6k); CPU only 12.5k in NE, so CPU/peripheral cuts do not move NE
and are listed last, deprioritised.

## Method / calibration

- Harness `scripts/synth.py`: yosys (pnr-venv shim), GF180 tt liberty
  `gf180mcu_as_sc_mcu7t3v3__tt_025C_3v30.lib` (found via RUN152
  resolved.json), config152 file list, `GF180_SRAM_MACRO`, flatten,
  alumacc+share, RUN152 `AREA_0.abc`, dfflibmap, hilomap, synth_exclude
  cells dont_use. Variants in `variants/<name>/` override same-named RTL.
- Not identical to LibreLane (fewer opt iterations, no insbuf/splitnets/
  tie insertion): chip_top harness 1,267,008 µm² / 6,882 DFF vs RUN152
  chip_pads stdcells ≈1,121,356 µm² (3,408,857 − 2,287,500 pads) / 6,782
  DFF. Harness reads ~+13% high; use deltas, scale ≈0.885 for placed
  estimates. All µm² below are harness unless marked placed-est.
- Cell costs (tt liberty): dfxtp_2 59.27, dfsrtp_2 (async rst) 81.22,
  dlxtn/p_2 (latch) 41.71, mux2_2 26.34, xor3_2 46.10.

## Baseline (harness, AREA_0)

| block | µm² | DFF | note |
|---|---:|---:|---|
| metrology_v4 | 288,080 | 1,591 | acc+sum 10×64b, vdelay 32×18b, 18×18 mult, 3× HPF |
| meter_post_serial | 83,055 | 422 | acc80+p_shift64+thresh latches128+i_diff64 |
| soc_top (meter+post+MMIO) | 406,610 | 2,229 | NE "meter" 261k placed |
| droop_comp | 74,163 | 535 | histories+x_cur+y_new 378 flops, acc+shifted 76 |
| cic_decimator ×3 | 35,341 ea / 106,022 | 164 ea, all dfsrtp | NE 73.9k placed |
| chip_top | 1,267,008 | 6,882 | SRAM macros blackbox, area excluded |

## Ranked candidates (measured A/B, same harness)

### Tier 1 — exact / near-exact, no latches. Stack ≈ −136.6k chip_top est.

| # | candidate | Δ µm² measured | risk | verification |
|---|---|---:|---|---|
| 1 | **Meter 64b banks → 49b** (`meter49`): p/q/v2/i2/in2 acc+sum 64→49 (WINDOW=12800, \|prod\|<2^34, \|sum\|<2^47.65 < 2^48, sign-extend on MMIO read), count/q_terms 32→14 | **−35,808** (288,080→252,272) | Low. Exact only while WINDOW≤~16k and 18b samples; assert/guard parameter | Boundary vectors: full-scale ±, window sum vs 64b golden; formal range assert |
| 2 | **Serial meter multiplier, direct-to-acc** (`meter49b_serialmul2`): 18×18 comb mult → 18 bit-cycles/phase accumulating a_shift49 into the phase acc; 5 phases = 100 cy/sample (budget 1,562 cy @10 MHz/6.4 kHz) | **−32,241** vs meter49b (243,191→210,950); bound without mult was −39,623 | Med-low. Exact arithmetic; busy window 6→103 cy, window_done +9.7 µs; sample_valid arriving while busy is dropped (as before, wider window) — TBs driving samples faster than ~103 cy break | Cycle-accurate golden vs parallel mult incl. −131072 edge; sample-rate assertion; window_done latency check in fw/TB |
| 3 | **meter_post narrow+de-latch** (`post_narrow_delatch`): p_shift64→49, acc80→65, drop creep/tamper latches (128b) + i_diff_abs_lat64 (tamper decided at load, 1 flop) | **−30,024** (83,055→53,032), DFF 422→190 | Med-low. Pairs with #1 (truncates p_sum>49b otherwise). Creep compare reads live creep_thresh: fw write inside the 17-cy compute now affects result (was snapshot). Sums/gain inputs are stable across window by construction | Golden p_cal/creep/tamper vs current; fw rule or test: no thresh write during compute, or accept documented race |
| 4 | **soc_top de-latch** (`soctop_delatch_thresh50`): drop p_cal_lat64 (post p_cal only changes at result_valid, so MMIO read value identical at all times — exact), creep/tamper thresh regs 64→50b | **−15,371** at soc_top level | p_cal part exact. Thresh50 as prototyped truncates writes ≥2^50 (readback + compare change) — **must saturate, not truncate**, to preserve compare semantics; readback of huge values still differs | MMIO readback tests; thresh boundary ≥2^50 with saturating store |
| 5 | **Meter misc exact** (`meter49b` − meter49): sat18 comparator→sign-extension check, v_prev 18b→sign bit, since_zc/period 32→17b saturating | **−9,082** (252,272→243,191) | sat/v_prev exact. Period saturates at 131,071 samples (f<0.049 Hz / no-ZC >20.5 s): period_samples semantics change only there | sat18 exhaustive-ish sweep; ZC period golden incl. no-signal case |
| 6 | **CIC async→sync reset** (`cic_sync`): all 164 flops/ch are dfsrtp_2 (81.22) → dfxtp_2 (59.27); also removes async-reset SN net routing in NE | **−2,825/ch, −8,476 ×3** (35,341→32,515) | Med-low. Requires mclk running while rst_n_m asserted to clear state; stale sample_out until then (droop flush covers). rst_n_m already sync-deasserted | Reset sequencing test: mclk stopped/started during reset; first-sample validity vs droop flush |
| 7 | **HPF serialize** (`meter_serial_hpfserial`): 3 parallel hpf_next+sat18 → 1 muxed, 3 cy/sample, raw samples latched in v_r/i_r/in_r | **−4,017** (210,950→206,933) | Low. Exact; +2 cy latency. Muxes eat most of the 2-datapath saving (bound was −33,690 incl. state) | HPF golden per channel, CP004 step/DC cases |
| 8 | **Droop exact smalls** (preneg + clamp sign-ext check + coeff regs→combinational bit-select): −2,169 −158 −865 | **−3,192** (74,163→70,971) | Low. coeff_bit index at bit_idx=0 reads coeff_const[15] (X in sim, unused) — guard before adoption | Droop golden impulse/DC/sat; X-prop check |
| 9 | **CIC explicit 23b** (`cic23_sync` vs `cic_sync`) | **−26/ch only** | — Synthesis already prunes 36b state to 23b (164 DFF = 6×23+26). Widths are *not* a lever; c1/c2 already dead-code removed. Keep explicit 23b for clarity/area-model honesty | Bit-exact vs 36b (mod-2^23 argument: output uses comb[22:4] only) |

### Tier 2 — latch banks (big, needs latch timing/DFT sign-off)

Latch = 41.71 vs flop 59.27, and latch write-decode is far cheaper than
flop enable-muxes, so measured savings exceed the 17.56/flop cell delta.

| # | candidate | Δ µm² measured | risk | verification |
|---|---|---:|---|---|
| 10 | **vdelay 32×18 flop→latch** (`meter_serial_hpf_latchvd`): write-enable = busy&&phase==5 | **−27,177** (206,933→179,756), 576 latches | Med-high. No reset (safe: Q gated by `filled` until written 32×; X in sim before). Enable falls after phase flop clk-to-Q while data f_f changes later — latch hold/time-borrowing STA, scan/DFT, enable glitch. Safer: enable = we & !clk (transparent low phase, closes at edge) | Latch STA (setup/hold/time-borrowing), gate-level sim with SDF, DFT scan plan, filled/Q golden |
| 11 | **Droop histories/x_cur/y_new flop→latch, two-phase shift** (`droop4_latch2phase`): xh/yh/x_cur/y_new 378 latches; history shift split hist_we1 ([1]<= [0]) then hist_we0 ([0]<=new) +1 commit cy. **Naive simultaneous latch shift is wrong** ([1] captures new [0]) — first prototype had this bug | **−15,533** vs Tier-1 droop (70,971→55,438); −18,725 vs base | Med-high, same latch issues as #10. Flush dummy samples still zero histories. Enables are flop decodes (busy/term_idx) | As #10 + droop golden incl. flush, history-shift directed test |
| 12 | CIC d1/d2/d3+sample_out latch (87/ch), shared-CIC only | est −1.5k/ch (17.56×87 + decode) | Parallel CIC: d-latch transparent during decimation cycle feeds comb_out — race, needs phase-gated enable. Integrator latches impossible (self-add feedback while transparent) | Phase-enable timing proof; comb golden |
| 13 | CPU RF / AES state / LCD fb / UART+SPI FIFO latch banks | est RF −17.5k (992×17.56), others 1–7k ea | Not NE. Same latch sign-off cost, spend it on #10/#11 first | — |

### Tier 3 — structural / synthesis options

| # | candidate | Δ µm² measured | risk / note |
|---|---|---:|---|
| 14 | **ABC script: yosys default vs LibreLane AREA_0** (`logs/abc_default.abc`: strash/fraig/scorr/dc2/dretime/&dch/&nf) | chip_top base **−27,504** (1,267,008→1,239,504); full-NE stack −22,275; meter −9,222, droop −1,554, CIC −2,606/ch | Harness runs abc twice, no -constr; LibreLane result may differ. No SYNTH_ABC_SCRIPT config found in installed LibreLane — test via SYNTH_STRATEGY AREA 1/2, SYNTH_ABC_AREA_USE_NF=1 (&nf map), SYNTH_ABC_USE_MFS3=1 in real LibreLane A/B before believing. Timing slack is huge (100/76 ns), area script should win |
| 15 | Shared 3-ch CIC datapath (`cic3_shared` prototype: one 23b adder, 9 cy integrators + 9 cy comb after bit_valid, en period 16 mclk) | −14,890 vs 3× async base (104,502→89,612); **−7,855 vs 3× sync-reset** | Med. State flops unchanged (414), read/write muxes eat adder saving. valid delayed ≤18 mclk (droop budget 2,048). Combine with #12 latch d/out for ~−4.6k more. Prototype not verified — comb tmp/d sequencing needs golden test |
| 16 | Droop sat18 serialize (3 cy commit, 1 sat unit) | **+990 — rejected** | Mux/write-decode > saved sat units; nosat bound (−9,512) was misleading (y_new high-bit pruning) |
| 17 | Droop shifted38 elimination (Horner/right-shift MAC) | est −1–2k | acc+shifted 76 flops; Horner needs term_acc≈acc width, right-shift needs +13 guard bits. Low value vs risk |
| 18 | Flatten / retime / clock gating | 0 / already / negative | SYNTH_HIERARCHY_MODE=flatten already; AREA_0 already contains `retime -M 5` + `retime`; abc -dff fails with AREA_0 script (not structurally hashed). Clock gating adds ICG area (no ICG cell in liberty; dlxtn+AND), power-only: dsp_clk already latch-gated, cpu sleeping/WFI exported but unused in chip_top, CIC/droop run at fs rate on mclk. SYNTH_CLOCKGATE_* all null — enabling it will not shrink NE |
| 19 | MMIO decode/read-mux (soc_full 9-way 32b priority mux, DEADBEEF default; soc_top 21-reg read mux) | est −1–3k, unmeasured | ABC already optimises case muxes; OR-mux with one-hot decode is the usual alternative. DEADBEEF→0 is a firmware-visible change, do not do silently. Not NE-dominant |
| 20 | Share meter serial MAC with droop MAC / post | not quantified | Different clock domains (clk/dsp_clk vs mclk), CDC + arbitration; NE placement benefit only if shared block lands NE. Skip unless Tier1+2 insufficient |

## Combined stacks (measured)

| stack | soc_top µm² | chip_top µm² | Δ chip |
|---|---:|---:|---:|
| baseline | 406,610 | 1,267,008 | — |
| Tier1 only (est: full − latch deltas #10/#11) | ~283,900 | ~1,130,400 | **−136,600 (−10.8%)** |
| Tier1+2 (`variants/chip_full_ne`: meter_serial_hpf_latchvd + post + soctop + droop4 + cic23_sync) | **256,678 (−149,932, −36.9%)** | **1,087,704** | **−179,304 (−14.2%)**, DFF 6,882→5,431 + 955 latches |
| Tier1+2 + abc-default script | — | 1,065,429 | −201,579 (−15.9%) |

NE placed estimate (proportional to synth deltas): meter −96k,
droop −15k, CIC −6k ⇒ NE ≈444.6k→~328k (−26%), occupancy 58.7%→~43%
if the NE region/placement assignment is unchanged. ABC-script gain
would add a few k more in NE. This is the lever Mission152 spreading
could not provide; DRT result still needs a PnR rerun to claim.

## Deprioritised (not NE; do not spend NE effort here)

Synth baselines: cpu_rv32imc 315,859 (1,587 DFF: RF 992, CSR 162,
mul/div state 289), aes128 118,780, boot_loader 47,377, trng 39,428,
uart 37,075, lcd 31,323, spi 27,361, rtc 24,894, relay 17,843.
Known cuts if total area ever matters: CPU mul/div state sharing
(separate 160b mul + 129b div state, never simultaneous; right-shift
mul halves mcand/adder) est −8–12k; csr_mie 32→10b (only bits 25:16
wired) −22 flops; RF latch −17.5k est (SRAM RF is far worse: 4×
1024×8 macros ≈618k vs RF ≈90k); AES st/tmp/rk 384b latch/sharing;
boot crc_a/crc_b+len/seq duplicate header regs ~130b; LCD fb128,
UART/SPI FIFO 128b ea, TRNG fifo128+shift32 latch banks; RTC
prescale/pre_cnt/subsec overlap. None move NE (CPU 12.5k there).

## Recommended adoption order (for parent/owner decision, none adopted)

1. Tier1 #1+#3+#4 (49b banks + post + de-latch, saturating thresh) —
   biggest exact block, one golden-model regression.
2. Tier1 #2+#7 serial meter (latency contract documented) and #5/#8/#6.
3. LibreLane ABC A/B (#14 strategies) on the Tier1 netlist.
4. Tier2 latches #10/#11 only with latch STA/DFT plan; they are
   −42.7k of the −179.3k stack.
5. PnR rerun; claim NE/DRT improvement only from placed results.

## Artefacts

- `scripts/synth.py`, `scripts/make_*.py` — harness + variant generators
- `variants/` — every prototyped variant (incl. rejected/bound ones;
  `*_bound` are non-equivalent area ceilings, not candidates)
- `logs/` — yosys logs + .ys scripts per run; `results.csv` — summary
