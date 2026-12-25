# Mission054 — fix Mission051/052 retained (2026-12-25, overnight local-only)
Verdict: **CONDITIONAL_PASS — LDO ff/tt ringing FIXED (Cc5/Cfb1/Rz5k/
Cout33nF+ESR0.5/pass200/buf8: settle-to-10mV 1.7–2.6 µs, step err@10µs
≈0, PSRR@819k 16.4–20.3 dB tt/ff/ss, dropout regulates at VDD2.6 V/5 mA);
ref hybrid PVT+MC qualified (err381 −0.88..+0.16 mV PVT, MC σ0.46 mV,
peak 70 mV retained); bandgap casc22+Cvref startup PVT measured — Cvref
100 pF breaks cold startup timing (ss−40 >200 µs, still rising), Cvref
47 pF is the compromise (settle ≤193 µs, PSRR@819k 45.4 dB); chop ripple
twin-T notch 0.44→0.11 mVpp but 36 mV DC drop into 10 MΩ (needs buffer),
sync fchop=fs/8 places ripple out-of-band, sampled DC shift −0.10 mV;
driver chopped SC settling FIXED by x2-scaled OTA (err381 0.34 tt /
3.41 ss105 mV vs 9.78/18.75 base, Cl22p/Ck2p slam). Retained FAILs below,
none relaxed.** Production HOLD. No push, no ZIP.
ngspice-42 GF180MCU sm141064, −40..+105 °C, VDD tt3.3/ss3.0/ff3.6,
fs=819.2 kHz. 615 decks/logs, 465 raw CSV. `python3 run054.py [stages]`
regenerates (CACHE=1 reuses raw; LDOSEL=/WINNER= env). Results:
results.json (+results_ldo_round1.json, results_pre_fix.json snapshots).
Base blocks reused: 049 blocks049, 051 blocks051, 052 src. New:
blocks054 (ldo054 = ldo051+Rg gate damping+cfo; ota_drv2_chop_x2).
CPU shared with parallel missions (load up to ~22); bounded decks.

## 1) LDO ff/tt ringing + dropout [051 retained; A: 2.5 V, 0.1–5 mA,
owner spec pending]
051 winner (Cc2/Cfb2/Cff10/Cout10n/ESR0) reproduced: step 0.1→5 mA
max 2.68–2.74 V, err@10 µs +152/−28 mV tt/ff, still ringing at 20 µs
window end. Screen (tt/ff, then PVT): ESR alone (0.2–2 Ω) does NOT damp
(err@10 µs up to ±176 mV, settle >20 µs); Rg1k gate damping, cfo5,
cff20, cfb5, ib200, ks0.25, pass100 all worse or neutral. Damping lever
is Cc2→5 pF + Cfb2→1 pF (settle 7.0/8.6 µs, err@10 µs +1.8/+5.9 mV) but
PSRR@819k collapses to 0.0/5.2 dB at Cout10n. Cout10n→22n restores
PSRR@819k to 18.5/20.0 dB with settle 4.75/5.83 µs; Rz1k→5k settle
3.33/3.65 µs, PSRR min 7.1/8.4 dB. PVT of Cc5/Cfb1/Cout22/Rz5:
PSRR@819k 13.7 (ff−40)–21.9 dB (ss105), step err@10 µs −1.6..+0.3 mV,
max ≤2.534 V, min ≥2.408 V, step-down err@10 µs −2.9..+25.3 mV
(ss105 worst), idd 263 µA.
Dropout: base pass50/buf2 regulates only ≥2.8 V tt, ss105 collapses
below 2.8 V (op vout negative = latch in DC sweep, labelled);
pass100 → 2.65 V tt; **pass200 (2000 µm) + bufm8/ibuf50 µA regulates
2.490–2.493 V at VDD2.6 V/5 mA all corners** (2.55 V: tt/ff ok,
ss105 2.466–2.473 V). Load reg 0.1–5 mA ≤1.6 mV.
Combined pick **fp2_cout33** = Cc5/Cfb1/Rz5k/Cff10/ESR0.5/Cout33n/
pass200/buf8/ib50/ks0.5: tt/ff105/ss105 PSRR@819k 16.4/18.8/20.3 dB,
PSRR min 8.3/7.2/9.0 dB, step settle10mV 1.71/2.31/2.59 µs,
err@10 µs ≈0.0 mV, max ≤2.518 V, min ≥2.440 V, step-down err@10 µs
−0.1/+3.5/+7.3 mV, idd 213 µA (was 263). ff−40/ss−40 for fp2_cout33
NOT run; dropout of exact fp2_cout33 NOT run (pass200/buf8/ib50 dropout
measured at Cc2 comp + final_pick ks1 variant, both regulate 2.6 V).
**Retained**: external Cout 33 nF + ESR≈0.5 Ω assumed [A]; PSRR min
only ~7–9 dB (peaking >819 kHz); idd 213 µA high; step-down settle
to 10 mV still 17.7–20 µs (err@10 µs small but tail); owner
load/PSRR/step/dropout spec still pending — no PASS claim vs spec.

## 2) Ref hybrid divider+follower PVT/MC [051 retained]
Hybrid k0.25 (31 µA follower) + Rth23.6k divider + Cdec10p, single-slam
800 fC TB as 051 (worst-case, labelled), PVT 5 corners up/down:
err381 −0.88 (ff105 up)..+0.16 mV, err534 ≤0.024 mV, pre-offset
≤0.008 mV, idd 30.8–31.1 µA. Peak err 70.1–70.2 mV retained
(charge-share 1p/(1p+10p)·0.8 V — peak vs err381 tradeoff unchanged;
Cdec30p peak 25.5 mV but err381 +3.1..+4.4 mV). k0.5 (62 µA):
err381 ≤0.012 mV. k0.125: err381 −1.57..−3.19 mV.
MC mismatch (sw_stat_mismatch=1): tt27 n=12 err381 mean −0.44 σ0.46 mV
(min −1.20, max +0.60), pre-offset σ0.39 mV; ss105 n=8 err381 mean
−0.85 σ0.39 mV. Small-n labelled; cap mismatch not modelled (ideal caps).
Periodic kick at fs (switch stays on 534 ns, reset each cycle, labelled
TB): tt/ss err381 −0.38/−0.59 mV = single-slam; **ff105 periodic
err381 −12.93 mV, peak 175.7 mV — follower ringing undershoot at ff
under periodic load, retained**; k0.5 periodic ff err381 −0.46 mV
(peak still 175.4 mV) — k0.5 fixes periodic ff at 2× current.
Real divider (47.2k/47.2k, Vcm=VDD/2): assist resistor vtap→out
degrades err381 to +2.5..+4.5 mV (tap coupling); Ctap10/30p worse
(+3.8..+9.2 mV, rejected). No-assist pure follower k0.25 err381
−2.2..−4.5 mV (vtap pulled via input coupling; Ctap30 improves to
−1.5..−3.2 mV); **no-assist k0.5 err381 +0.03/−0.09/+0.02 mV
tt/ss/ff, total idd 94–100 µA incl. 35 µA divider**. Recommendation:
k0.5 no-assist if µA budget allows, else k0.25 hybrid with ideal-tap
assumption removed from claim. ADC-KICKBACK stays CONDITIONAL
(TB ≠ in-modulator).

## 3) Bandgap casc22+Cvref startup PVT + chop ripple notch/sync
[052 retained]
Startup ramps 1/20/200 µs, Cvref100p: tt settle1% 161/171/269 µs,
ss105 109/120/232 µs, ff105 65/79/180 µs, ff−40 175/>200/286 µs,
**ss−40 FAIL: vref only 0.34/0.33/0.46 V at 200/200/400 µs, still
rising linearly (~0.3–1.9 mV/µs = Cvref charging current-limited)**.
No-Cvref control tt/ss105 settle 33/30 µs (20 µs ramp), peak ≤1.226/
1.218 V; slow-ramp ss105 peak 1.299 V retained. Cvref470p: tt/ss
vref 0.11/0.10 V at 200 µs (~2 ms extrapolated [E]) — NOT usable
without precharge. Assist current into vref node (2–20 µA pulses,
behavioural) latches servo high (vref 1.42–3.13 V) — rejected;
delayed-connect Cvref470 at 40 µs: tt final 1.203 V settle 251 µs,
ss−40 collapse 0.12 V — rejected as drawn.
**Compromise Cvref47p**: startup settle1% (20 µs ramp) tt 95 µs,
ss−40 193 µs, ff−40 106 µs, final 1.2123–1.2167 V, no overshoot
peak=final; PSRR DC/100k/819k/1M tt 48.7/50.1/45.6/45.6 dB,
ss105 48.1/49.8/45.4/45.5 dB (Cvref100p: 52.0 dB @819k; Cvref22p:
39.1 dB, settle 62–117 µs). POR/bias_valid blanking must cover
≥~200 µs at ss−40 with Cvref47p (POR42 owner-reserved, unchanged).
Chop ripple casc23 fchop=102.4 kHz (=fs/8 sync): Cvref100p ripple
1.82 mVpp tt / 1.26 ss105, mean 1.1968/1.1951 V (shift −18.6/−20.7 mV
vs unchopped 1.2154/1.2158 — larger than 052's −6 mV at 100 kHz/2
corners; mean still drifting −0.4 mV over 300–400 µs window, labelled);
Cvref470p ripple 0.43/0.31 mVpp; Cvref1n 0.42/0.43 mVpp (no gain,
charge-injection floor). Twin-T passive notch @102.4 kHz (R155.4k/
C10p) after Cvref470p: ripple 0.44→0.114 mVpp tt, 0.33→0.111 ss105,
**but DC drop 36 mV into 10 MΩ load** (310 kΩ series) — needs buffer
or ≫10 MΩ load, area of 155k poly + 40p caps not floorplanned.
RC LPF control (155k/10p): 0.19/0.14 mVpp, DC drop 18 mV — notch
better ripple, worse DC. Sync sampling analysis: at fchop=fs/8 the
sampled ripple sequence traverses 8 phases (sampled pp ≈ ripple pp,
not the right metric); in-band term is the sampled mean deviation
−0.10 mV tt / −0.07 mV ss105 (Cvref470p, phase-dependent ±0.02 mV),
ripple energy sits at 102.4 kHz for decimation notch [analytic,
labelled]. Unsync 100 kHz control ripple same 0.43 mVpp.
**Retained**: chop mean shift −19..−21 mV (trim-able only if
PVT-stable — 2 corners, NOT qualified), ripple ≥0.31 mVpp without
notch+buffer, startup blanking ≥200 µs, Cvref area, tran-noise
chopped verification still NOT done (052 analytic estimate stands).

## 4) Driver chopped SC settling [052 NOT_QUALIFIED]
TB: ota_drv2_chop follower Vin1.81 V, Cl22p, Ck2p slam from 2.61/1.01 V
(±0.8 V, 1.6 pC), kick at 60 µs, fchop102.4 kHz, chop-edge vs
mid-phase. Base ib3: peak 63–64 mV, err381 9.78 tt / 18.75 ss105 /
10.89 ss−40 / 9.84 ff105 mV, err534 4.12/10.30/4.45/4.18 mV,
err1µs 0.28/1.43 mV, idd 52/45 µA. Chopping itself ≈ neutral
(unchopped err381 9.92/18.72 mV; phase offset <1 mV effect).
Bias-resistor scale-up ib6/12/24 (drv_bias R change) WORSE
(err381 up to 31.4 mV ss105 ib24, pre-offset −2.4 mV) — bias_gen_lp
operating point shifts; rejected. Cl22→5p: err381 −0.61 tt /
−1.42 ss105 but peak 206–209 mV. Ck2→0.5p: err381 1.91/3.98 mV.
**Fix ota_drv2_chop_x2** (all core m×2, chop TG W20→40, same bias
resistors): Cl22/Ck2 err381 **0.34 tt / 3.41 ss105 mV**, err534
−0.03/+0.30 mV, peak 62.3 mV, idd 95/81 µA; x2+Cl10 err381
+0.03/−2.99 mV, peak ~120 mV. Area ~2× driver [E], flicker of x2
NOT re-measured (input WL×2 should help [E], not claimed), MC NOT run.

## Retained FAILs / next
1. LDO: Cout33n external+ESR assumed, PSRR min 7–9 dB, idd 213 µA,
   step-down tail, fp2_cout33 ff−40/ss−40 + exact dropout NOT run,
   owner spec pending.
2. Ref: peak 70 mV (k0.25/C10) or 175 mV periodic ff peak; k0.5
   costs 62–100 µA; MC small-n, cap mismatch unmodelled.
3. Bandgap: Cvref47p startup blanking ≥200 µs ss−40; chop mean shift
   −19..−21 mV; notch needs buffer; tran-noise NOT done; trim TC,
   unchopped noise, driver flicker spec: unchanged from 052.
4. Driver x2: area/idd ×2, flicker/MC/layout NOT run.
5. Layout/DRC/LVS/PEX all blocks, POR42, foundry: NOT_RUN/reserved.
Files: blocks054.spice, run054.py, analyze054.py, results.json,
decks/ logs/ raw/, run054_*.log. No push, no ZIP (parent).
Production HOLD.
