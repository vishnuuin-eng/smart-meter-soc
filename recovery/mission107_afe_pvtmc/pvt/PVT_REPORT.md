# Mission107 child A — AFE PVT transistor reruns (PGA096 + LDO098)

2026-12-27. GF180MCU smart meter, schematic only, layout gated, production HOLD, **no push, no zip**, gates ≤105°C, ngspice-42. [M]=measured. No candidate change, no spec relaxation: existing decks adapted only in process lib / temp / Vdd (PGA clock pulse+Ven follow Vdd; LDO nodeset retained verbatim — see diagnostic). BG x4 (105/106, SNDR20 85.17–85.36 dB) NOT_RUN in this child. AFE NOT closed, 0 fully qualified.

## Plan / anchors
60 decks: process tt/ss/ff × temp −40/27/105 °C @3.3 V (9) + supply 3.0/3.6 V at tt27, ss105, ff−40 (6) = 15 conditions; PGA 15×dv(−20/0/+20 mV)=45 tran, LDO 15 OP/PSRR-AC @iload 5 mA (worst-PSRR load in 098) + 1 diagnostic deck. All 60 rc=0, no error/abort/timestep lines (gmin/source-stepping warnings in 5 LDO logs, as in 098 harness; final OPs below).

Anchors reproduced **exactly** before sweep [M]: PGA tt27/3.3 gain +0.281% asym 0.071% ripple 26.46 mVpp; ss105/3.0 +0.555/0.199/22.06; ff−40/3.6 −0.505/0.049/29.75 (096 table). LDO tt27/3.3 il5 vout 2.492296 V PSRRmin 32.27 dB; ss105/3.0 2.492028 V / 30.67 dB; ff−40/3.6 2.492799 V / 42.46 dB (098 final).

## PGA096 PVT [M] — gates |gain err|≤2%, asym≤0.5%

| cond | gain err % | asym % | offset µV in-ref | ripple mVpp | Idd mA | oxide bound V | verdict |
|---|---:|---:|---:|---:|---:|---:|---|
| ttm40_v3p3 | +0.226 | 0.050 | -2.3 | 25.49 | 0.3801 | 3.389 | PASS |
| tt27_v3p3 | +0.281 | 0.071 | -0.4 | 26.46 | 0.3786 | 3.312 | PASS |
| tt105_v3p3 | +0.325 | 0.011 | +2.8 | 26.37 | 0.3781 | 3.251 | PASS |
| ssm40_v3p3 | +0.601 | 0.143 | -0.8 | 23.37 | 0.3741 | 3.458 | PASS |
| ss27_v3p3 | +0.599 | 0.080 | +2.0 | 24.05 | 0.3724 | 3.429 | PASS |
| ss105_v3p3 | +0.415 | 0.109 | +5.5 | 24.28 | 0.3702 | 3.356 | PASS |
| ffm40_v3p3 | -0.325 | 0.011 | -1.9 | 28.04 | 0.3877 | 3.274 | PASS |
| ff27_v3p3 | -0.262 | 0.010 | -1.3 | 29.11 | 0.3867 | 3.222 | PASS |
| ff105_v3p3 | -0.187 | 0.029 | +0.6 | 28.95 | 0.3832 | 3.150 | PASS |
| tt27_v3p0 | +0.477 | 0.131 | +0.0 | 24.69 | 0.3731 | 3.012 | PASS |
| tt27_v3p6 | +0.106 | 0.006 | -1.0 | 27.65 | 0.3855 | 3.670 | PASS |
| ss105_v3p0 | +0.555 | 0.199 | -2.4 | 22.06 | 0.3649 | 3.032 | PASS |
| ss105_v3p6 | +0.209 | 0.014 | +10.3 | 25.57 | 0.3746 | 3.718 | PASS |
| ffm40_v3p0 | -0.106 | 0.104 | -2.1 | 26.13 | 0.3799 | 2.989 | PASS |
| ffm40_v3p6 | -0.505 | 0.049 | -2.6 | 29.75 | 0.3956 | 3.641 | PASS |

**PGA 15/15 PASS [M]: gain err -0.505…+0.601% (worst |err| 0.601% ss−40/3.3, margin 1.40 pp), asym max 0.199% at ss105_v3p0 (margin 0.301 pp — better than 096 paired-corner max 0.242% at ss−40/3.0, not in this grid), ripple ≤29.75 mVpp, offset -2.6…+10.3 µV nominal (mismatch MC offset sd 364 µV ss105 from 096 stands), Idd 0.365…0.396 mA.** Gain/asym improve with Vdd (ss105: +0.555%/0.199% @3.0 → +0.209%/0.014% @3.6); low-Vdd+ss is binding. Oxide bound max 3.718 V at ss105/3.6 (bootstrap above rail; 096 ff bound 3.641 V retained, now 3.718 V worst in grid — no oxide gate claimed, reliability check owed). Fold noise/THD NOT_RUN here (096: fold 0.5076 µV ss105, MC max 0.5484/0.55 thin — stands).

## LDO098 PVT [M] — iload 5 mA, ideal Vref 1.216 V fixture

| cond | vout V | Iq µA* | PSRRmin dB (100 Hz–10 MHz) | @MHz | PSRR 819.2 kHz dB | verdict |
|---|---:|---:|---:|---:|---:|---|
| ttm40_v3p3 | 2.492275 | 533.7 | 29.56 | 1.78 | 37.43 | vout PASS prov. |
| tt27_v3p3 | 2.492296 | 532.5 | 32.27 | 1.58 | 37.45 | vout PASS prov. |
| tt105_v3p3 | 2.492367 | 531.4 | 36.25 | 1.41 | 39.16 | vout PASS prov. |
| ssm40_v3p3 | 2.492184 | 529.2 | 28.38 | 1.58 | 35.10 | vout PASS prov. |
| ss27_v3p3 | 2.492150 | 527.8 | 29.78 | 1.41 | 33.72 | vout PASS prov. |
| ss105_v3p3 | 2.492122 | 526.7 | 30.98 | 1.12 | 32.79 | vout PASS prov. |
| ffm40_v3p3 | 2.492797 | 535.1 | 42.45 | 5.01 | 51.26 | vout PASS prov. |
| ff27_v3p3 | 2.492797 | 535.5 | 44.06 | 4.47 | 50.56 | vout PASS prov. |
| ff105_v3p3 | 2.492797 | 539.9 | 45.52 | 4.47 | 49.86 | vout PASS prov. |
| tt27_v3p0 | 2.492150 | 528.8 | 29.14 | 1.41 | 33.92 | vout PASS prov. |
| tt27_v3p6 | 2.492798 | 534.3 | 44.50 | 4.47 | 50.10 | vout PASS prov. |
| ss105_v3p0 | 2.492028 | 523.0 | 30.67 | 1.12 | 32.13 | vout PASS prov. |
| ss105_v3p6 | 2.492428 | 530.5 | 38.51 | 1.26 | 40.65 | vout PASS prov. |
| ffm40_v3p0 | −0.149818 as-run / 2.492238 diag | — / ~535 diag | 1.12 as-run / 28.29 diag | 1.78 diag | — | solver OP degenerate, see below |
| ffm40_v3p6 | 2.492799 | 535.6 | 42.46 | 5.01 | 51.30 | vout PASS prov. |

*Iq = Idd − iload − bleeder [E]. Provisional vout gate ±1% of 2.493 V (097).

**LDO vout 2.492028…2.492799 V across all 15 conditions (diag-corrected), spread 0.77 mV, 15/15 inside provisional ±1%, no circuit latch [M]. Iq 523–540 µA.**

**Retained finding — PSRRmin degrades at cold / low supply [M]:** 098 paired corners (ss@3.0, ff@3.6) gave ≥30.67 dB, but unpaired PVT at il5 mA gives ss−40/3.3 **28.38 dB**, ss27/3.3 29.78, tt−40/3.3 29.56, tt27/3.0 29.14, ff−40/3.0 28.29 (diag), all near 1.1–1.8 MHz; PSRR at 819.2 kHz chop still 32.13–51.30 dB. 30.7 dB was a 098 result, not a formal gate — no spec invented/relaxed; if a PSRRmin ≥30 dB-class gate is adopted, cold/low-V fails and needs loop/compensation work. Startup inrush 58.9 mA (098) NOT_RUN here, stands.

**Diagnostic (1 extra deck):** ff−40/3.0 as-run OP landed degenerate (vout −0.150 V, Idd 20.31 mA, gpre 0.53 mV — current-limit bistability signature) because retained 098 nodeset vpre/vsw=3.3 V sits above the 3.0 V supply. With nodeset scaled to 3.0 V, all else verbatim: vout 2.492238 V, Idd 5.635 mA, PSRRmin 28.29 dB @1.78 MHz. Solver landing, not circuit latch; original deck/log retained, not overwritten.

## Verdict / retained
PVT (process×temp @3.3 V + supply extremes on 3 diagonals) does not break PGA096 gain/asym gates (15/15) or LDO098 vout regulation (15/15 prov.); it **does** expose LDO PSRRmin 28.3–29.8 dB at cold/low-V vs 30.67 dB paired-corner min. Failures retired: 0 (evidence slice). Fully qualified: 0. Retained: LDO PSRR cold/low-V, startup inrush/board limit, MC bistability 2/80 (098), PGA fold-MC thin margin + ss105 offset MC + oxide bound 3.718 V, BG flicker/SNDR thin margin (106), ideal LDO ref/bias fixtures, layout/PEX/DRC/LVS owed, full-grid supply×process×temp (27 cond) and MC-in-PVT NOT_RUN. Next: decide PSRR gate; if ≥30 dB, LDO compensation slice at ss−40/3.3+ff−40/3.0 il5 before layout.

Reproduce: `python3 scripts/run_pvt.py anchor` then `python3 scripts/run_pvt.py all` (cached decks skipped; writes results_all.json; results_pvt.json = all + diagnostic). Decks/logs/raw in `decks/ logs/ raw/` (raw ~100 MB regenerable).
