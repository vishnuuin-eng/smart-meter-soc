# Mission 033 — OTA PM fix + flicker chopped evidence (iteration B)
ngspice-42, decks derived from mission030_sim frozen decks, temp ≤105C. No push/ZIP.
Results: results_ac.json, ac_table.txt, results_flicker.json, results_noise033.json, results_tran_cl3.json. Decks/logs/raw in mission033_pm_flicker/ (raw tran 16MB×2 local).

## 1. Root-cause correction: AC deck bias ≠ SC deck bias
Mission030 AC/noise decks: Ipb=Inb=12u → tail≈96u, fold≈66u/side, IDD 0.159mA.
Nom/SC decks: separate pb_tail_in 24u / pb_fold_in 20.73u → tail≈192u, fold≈114u/side, IDD 0.267–0.270mA; nb_cascn generator still fed from 12u pb_tail.
So mission030 PM/noise were measured at ~half bias. At true SC bias ("biasmatch", nb gen unchanged) the PM failure MOVES corner:
| core125 biasmatch Cl=1p | gain dB | UGB MHz | PM deg |
|---|---|---|---|
| ss105 | 93.0 | 14.75 | 40.9 PASS |
| ss-40 | 101.1 | 18.93 | 41.3 PASS |
| tt27 | 119.8 | 20.52 | **19.7 FAIL** |
| ff105 | 108.9 | 18.19 | **22.2 FAIL** |
| ff-40 | 115.5 | 24.80 | **25.8 FAIL** |
clean029 biasmatch: ss105 92.6/14.57/37.7 PASS, tt27 120.2/20.02/20.8 FAIL.
Also pre-existing: ss105 gain collapses 117.9→93.0dB at true bias (na=0.99V, nd1a=0.45V vs tt na=1.57V — headroom/saturation loss at ss105/3.0V; not caused by any variant below). Finite-gain SC error still ~1/(βA)=45ppm at β=0.5, but saturation margin needs its own disposition.
Warning: naive bias raise via Ipb/Inb (v1/v6) also moves nb_cascn 1.53→2.20/1.87V and collapses gain to 76/87dB — invalid, discarded.

## 2. PM fix that passes all corners at true bias: +2pF output comp cap (Cl total 3pF)
No device/bias change. core125 biasmatch Cl=3p:
| corner | gain dB | UGB MHz | PM deg (gate ≥28) |
|---|---|---|---|
| ss105 | 93.0 | 8.75 | 42.4 PASS |
| ss-40 | 101.1 | 11.42 | 41.2 PASS |
| tt27 | 119.3 | 11.28 | 35.9 PASS |
| ff105 | 108.9 | 10.07 | 37.4 PASS |
| ff-40 | 115.4 | 13.50 | 39.6 PASS |
clean029 Cl=3p biasmatch: ss105 92.6/9.03/38.9, tt27 119.7/11.27/34.7 PASS.
At old half-bias AC deck Cl=3p ss105: core 117.1/7.74/34.0, Cl=2p: 117.5/9.66/29.7 (marginal).
Cost: UGB −41% vs biasmatch Cl1p tt (20.5→11.3MHz); closed-loop τ≈1/(2π·0.5·8.75M)=36ns ss105 vs ~534ns phi window (~15τ) — settling analytically ample. +2pF cap area (MIM ~order 1000µm², PDK-density dependent, not laid out).
Tran D spot-check (nom SC deck, Cl 1p→3p, same D extraction as mission030): ss105 D −195µV (base −147, Δ−48), tt27 −365µV (base −301, Δ−64), IDD unchanged 0.267/0.270mA. Nominal still <500µV gate but eats margin; MC/ff/cold D with Cl=3p NOT run — required before adoption.

Alternative: input pair m13→m11 + Cl=2p total (y_in11cl2/z_*): PM 34.5 tt / 47.2 ss105 / 35.2 ff105 / 37.8 ff-40 / 47.2 ss-40, gain 118.6/87.2/108.3/114.8/93.8, UGB 13.8/10.0/12.3/16.5/13.0MHz. Higher UGB, half the comp cap, but ss105 gain 87.2dB and input flicker area −15% (noise not measured for m11; m9 measured +29% unchopped flicker integral, below). D not run.
Input m9 alone (no cap): tt PM29.6, ss105 PM56.0 but gain78.0dB ss105 — reject as sole fix.

Rejected levers (measured): PMOS mirror half (m24→12,m6→3) PM 12.0 half-bias / 10.0 tt biasmatch; NMOS cascode m4→8 PM12.9; fold m11→6 gain collapse 26.7dB; clamp-diode shrink w10→2/5 no PM change (20.3/20.1 tt); branch-switch w3→1.5 PM16.7 tt; Rnb 45k→68k helps half-bias ss105 (22.0→24.3) but hurts biasmatch gain (93→82.4); bias16 intermediate (tail16/fold13.8) PM21.2 tt FAIL; in11 alone tt24.1 FAIL.

## 3. Flicker: chopped evidence = analytic ESTIMATE (not measured)
ngspice-42 has no transient-noise/PNOISE used here; no chopped-noise measurement exists. Estimate from measured unchopped inoise PSD (mission030 raw) + chop freq from nom deck PWL: period 2441.406ns → fchop=409.6kHz (SC clk 819.2kHz).
Method: S_chop(baseband) ≈ Σ_odd n 8/(π²n²)·S_in(n·fchop), integrated 10–500Hz. Flicker corner (fnoicor=1): ~48kHz ss105, 70–137kHz other corners; PSD@fchop ≈ thermal floor.
| ss105 core125 | unchopped 10–500Hz | chopped est. | SNDR@201mVpk unch→chop-est | SNDR@20mVpk unch→chop-est |
|---|---|---|---|---|
| fnoicor=1 half-bias | 9.99µVrms | 0.57µVrms | 83.1→108.0dB | 63.0→87.9dB |
| fnoicor=1 true bias (new noise deck) | 10.83µVrms | 0.53µVrms | 82.4→108.6dB | 62.3→88.6dB |
| fnoicor=0 true bias | 3.26µVrms | 0.51µVrms | 92.8→108.9dB | 72.8→88.9dB |
| fnoicor=1 in-m9 true bias | 13.97µVrms | 0.58µVrms | — | — |
All corners fnoicor=1 chopped est. 0.30–0.57µVrms (results_flicker.json). Note fnoicor=0 is NOT thermal-only: PSD still 1/f (504nV/√Hz@10Hz ss105 half-bias, corner ~4kHz), just ~11× lower flicker power.
Caveats — estimate excludes: SC sampled-noise aliasing (wideband OTA noise folded at 819.2kHz sampling; crude ENBW estimate is µV-order and may dominate the 0.53µV baseband figure), kT/C, charge injection/clock feedthrough demod, chop ripple/spike residual, duty mismatch, switch flicker. Therefore chopped SNDR ≥85dB is NOT proven; what is shown: flicker itself, if ideally chopped at 409.6kHz, contributes only ~0.53µVrms baseband at ss105 fnoicor=1 — the 78–83dB unchopped flicker wall is removable in principle, pending sampled-noise evidence (PSS/PNOISE or tran-noise in a capable simulator, or SC noise analysis).

## Verdict
CONDITIONAL: PM gate ≥28° met at all 5 corners (≤105C) at true SC bias by +2pF output comp cap (Cl=3p total), gain/UGB retained, D nominal spot-check pass with −48…−64µV shift. Not adopted: needs Cl=3p D MC + ff/cold, cap area/layout, ss105 gain/saturation disposition, and AC/noise decks permanently re-biased to SC bias. Flicker: analytic chopped estimate only, sampled-noise aliasing still open. Production HOLD unchanged.
