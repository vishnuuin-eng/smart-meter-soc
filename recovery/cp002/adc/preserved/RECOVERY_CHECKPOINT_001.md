# GF180-SMART-METER-RECOVERY-001 — Checkpoint 001 (M0 + M1 + parallel audits)
Date 2026-12-20. Baseline preserved; no design files modified; no spec relaxed.

## A. Executive decision
**CONDITIONAL_PASS for M0; OWNER_APPROVAL_REQUIRED at M1 gate.**
M0 sufficient to proceed with bounded investigation, NOT expensive campaigns:
workspace tools/PDK/checkpoints persist, smoke PASS, but magic+iverilog
apt-broken (restore via pnr/install_tools.sh before PnR/RTL-sim/LVS work).
M1 recommendation: Candidate A (retain ADC, R-EN gate) pending owner formal
disposition of 85 dB SNDR + standard-limits confirmation; Candidate C
(chop+loop redesign) only if 85 dB mandatory — and new evidence shows
chopping alone is NOT a fix (residual offset must be <<10 uV).

## B. Current baseline
Step 5bf 279acfb; fw 16,182 B/202 spare; die 3.3x3.3, logic ~1.03 mm2,
SRAM 3.109 mm2, keepout 0.33 mm2, AFE 4.77 mW tt. PDK ciel gf180mcu
354ca965...; LibreLane 3.0.17/OpenROAD e1af4a192d/ngspice-42/klayout 0.30.14/
netgen 1.5.336/pyosys 0.72/Python 3.12.3. Hashes: baseline_hashes.sha256 (491).

## C. Completed work
M0.1 audit (10,601 files/25.9 GB, 1 GDS cap array, claim+defect registers);
M0.2 env_init/env_check/smoke scripts; M0.3 smoke PASS (metrology exact,
ngspice, OpenROAD, overlay host 10/10). M1.2 ADC reproduction failing test;
M1.3 energy gaps (11); M1.4 imperfect-chopping experiment (new hypothesis);
M1.5 decision matrix. M2.1 routing baseline; M3.1 firmware audit;
M4.1 LVS/PEX root cause+plan; M6.1 traceability skeleton (20 rows).

## D. Quantitative results
- ADC repro (M=64, seed 20261220): sigma1.23mV spec 4.7%/med68.5dB/lock81.2%
  (5aw: 4.9/68.8/79.3); +10uV offset spec 0.0%/med67.0/lock100%;
  sigma 0.123mV identical 4.7% — existence not magnitude, reproduced.
- Failing test: m1_repro.py --assert-spec exit 1 (4.7% pass).
- Chopping: ideal fs/8-32 spec 53-58% (bimodal ceiling); residual 1%
  (~12uV) collapses to 6.2%; charge injection 1-4fC benign 48-52%.
  Residual threshold 0-1% unmapped — sweep r=0.03/0.1/0.3% before transistor work.
- R-EN: ADC <=0.013%, budget worst 0.387% vs proposed UNCONFIRMED 0.5%;
  R-SNDR FAIL dual-reported. Supply sensitivity est ~0.28%/100mV (gap).
- Routing: all resumes same RUN_2026-12-19_20-23-14 state (md5 identical);
  iter0 deterministic 1,933/5,811/10,355 checkpoints; preserved log ends
  iter4=259 (10,355->3,353->2,806->403->259); **231@iter5 UNVERIFIED, no file
  contains it** (lost in VM restart). Iter4: Short 73%, M2 192/M3 67,
  keepout-edge 33%, east 37%, VDD/VSS 45% — structural tail, may plateau >0.
  No seed recorded. Checkpointing DRT state is bottleneck fix.
- Firmware: text 16,182, bss 2,092, stack 852 (high-water unmeasured);
  main 4,326/ISR 1,598/get_one 1,256 (top5 52%); FLUSH overlay 1024/1024;
  gcc overflow 736B and build script defaults gcc (trap). 10% reserve needs
  1,436B freed: block-transfer cluster to overlay net ~1,370-1,450B recommended.
- LVS/PEX: root cause completeness (3 unconnected PCells, zero-node extracted
  instances, no golden schematic, ext2spice lvs strips parasitics), not tools;
  magic broken libGLU. Primitive pos/neg qualification plan written.
- PPA unchanged (no design change this checkpoint).

## E. Evidence classification
Reproduced: metrology, overlay host, fw size, ADC failure statistics,
chopping-residual collapse, routing config identity. Verified-from-evidence:
AFE schematic, SRAM PDN, cap DRC, DLMS host. Reported-unverified: 231@iter5,
chopping transistor behaviour. Failed: SNDR as-built, static offset fixes,
DRT convergence. Blocked: LVS/PEX, magic/iverilog. Not-started: compliance
limits, OTP/provisioning, tapeout entitlement, silicon.

## F. Defects
See DEFECT_REGISTER.md D-01..D-12. Updates: D-01 chopping residual constraint
added; D-02 231 unverified + structural tail; D-03 quantified path to reserve;
D-05 env_check gate mandatory before campaigns.

## G. Resources
Bounded: M1 experiment 2x~62s CPU, M=64/config; audits log/doc only;
no PnR/transistor campaign launched; no retries of failed experiments
without new hypothesis (imperfect chopping was new).

## H. Next execution task (exact)
1. Owner: M1 gate decision — formal disposition path for 85 dB (A vs C),
   after standard-limits confirmation (M6, needs IS16444/IEC text).
2. Bounded next engineering (no approval needed): chopping residual sweep
   r=0.03/0.1/0.3% behavioural; restore apt EDA layer (install_tools.sh,
   needs root/apt approval) then env_check PASS + tb_soc_fw rerun;
   DRT state checkpointing so restarts resume >iter0; firmware
   block-transfer-to-overlay for 10% reserve (event log born in overlay).
Acceptance: each with failing-first/regression evidence, dual R-EN/R-SNDR.
No major redesign/freeze/full AFE layout/tapeout without owner approval.
