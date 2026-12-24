# Mission040 — FC-mid OTA schematic closure: ss tail triode fix (2026-12-24)
Verdict: **CONDITIONAL_PASS — saturation/AC/D/PSRR/CMRR@500Hz/slew/startup closed
at schematic level; schematic NOT fully closed** (retained FAILs §6). Production HOLD.
ngspice-42, −40..+105 °C only, CM=1.65 V frozen, Cl=3 pF, VDD tt3.3/ss3.0/ff3.6.
Heads verified before work: smart 6893897 / AEIC d7b9b03 (Mission039 F3).

## Pick (smallest area meeting margin ≥+50 mV ss105, PM preferred, CM unchanged)
**tail16/L1, in8/L2, fold8/L6, ncasc3/L4, pmir4/L2, pcas16/L3 (Wunit10),
tail diode2/L1, Ipb 9 µA (Itail 72 µA), Ipb2 6 µA, Inb 10.5 µA.**
Gate+bias **3,060 µm²** (−40 vs FC-mid 3,100; −43% vs clean029 5,340).
IDD incl gen/trim 0.124–0.130 mA (tt27 0.127 mA / 0.42 mW @3.3 V; ss105 0.125/0.38 mW).
Root cause was current-density imbalance: tail 12 µA/finger (Vov 476 mV ss105)
vs input 3.6 µA/finger. Fix rebalances density (tail 4.5 µA/finger at L1)
and trims input 10→8 fingers, which also recovers PM (input-cap/nd-pole).
Integrated deck = Mission037 verbatim topology (chop TG+branch switches, diode
clamps, Mission025 trim DAC, gen034c trim bias, Rset-trim modelled) with only
tail/input/diode/Ipb changed. Labelled ideal fixtures unchanged: OTA bias
currents + diode mirrors (no real OTA bias gen), Vref 1.216 ideal (bandgap not
in loop), decoder ideal sources, Rset process-scale (no Rset MC).

## 1) Exploration (simulated, explore040*.py, OP ss105/ss−40 + AC ss/tt)
| variant | area µm² | tail margin ss105/ss−40 mV | PM ss105° | verdict |
|---|---|---|---|---|
| base tail6/in10 CM1.65 | 3100 | −174/−163 | 39.2 | FAIL triode (037) |
| tail12/d2, tail18/d3, tail24/d4 (L2) | 3240/3380/3520 | −31/−55, +35/−6, +75/+24 | 33.6/32.0/31.6 | PM pref FAIL |
| tail12/L1/d2 | 3100 | +90/+36 | 31.6 | PM pref FAIL |
| in16 / in20 alone | 3340/3500 | −120/−125, −97/−108 | 23.4/16.4 | FAIL both |
| Ipb6+Inb5.25 (Itail36) | 3100 | +52/+5 | 37.4 | UGB ss 4.69 FAIL hard |
| CM1.50 / 1.45 / 1.40 base | 3100 | −33/−24, +16/+25, +66/+75 | 36.4/36.9/37.6 | CM1.40 works, system change |
| CM1.50+tail12 | 3240 | +116/+90 | 35.5 | works, CM change |
| CM1.50+tail12+in9 | 3200 | +101/+79 | 37.4 | works, best noise PSD, CM change |
| tail12/L1+in8 | 3020 | +58/+12 | 37.1 | works, ss−40 margin thin |
| **tail16/L1/d2/Ipb9+in8 PICK** | **3060** | **+92/+37** | **36.4** | **smallest robust, CM kept** |
| tail20/L1+in8 | 3100 | +116/+55 | 36.2 | more margin, +40 µm² |
Key non-obvious result: fixing saturation at CM1.65 *drops* ss PM 39.2→31.6°
(branch 8.66→6.85 µA, nd pole); widening input collapses PM further.
(One explore variant tail16L1.5/Ipb9 was mis-biased Itail144 µA, discarded.
Explore-b area formula had +400 µm² error; table above is corrected.)

## 2) OP saturation — PASS all 27 grid combos
Process tt/ss/ff × −40/27/105 °C × VDD 3.0/3.3/3.6, follower CM1.65, code0.
Worst core margin **+37.2 mV (tail, ss−40/3.0 V)**; ss105/3.0 **+92.0 mV**
(target ≥+50 met), ss27/3.0 +59.4, all others ≥+173 mV. Bias devices ≥+461 mV.
Branch ss105 6.91 µA (was 8.66 triode-inflated). IDD grid 0.124–0.130 mA.

## 3) AC / PSRR / CMRR — PASS hard+preferred except ss UGB pref, CMRR DC full-range
| corner | gain dB | UGB MHz | PM° |
|---|---|---|---|
| tt27 | 118.2 | 8.03 | 42.8 |
| ss105 | 115.2 | 6.66 | 36.4 |
| ff−40 | 113.4 | 9.52 | 44.3 |
| ff105 | 103.5 | 7.08 | 43.5 |
Hard (≥60/≥28/≥5) PASS all; preferred (≥80/≥35/≥8) PASS except ss105 UGB
6.66<8 and ff105 UGB 7.08<8 (retained, same class as 036/037).
PSRR closed-loop @500 Hz: tt 116.0, ss 106.6, ff−40 113.9 dB PASS adopted ≥60.
PSRR @fchop 409.6 kHz: 59.7/**48.8**/63.9 dB (ss improved from 37.7; still
<60 if gate extended to fchop — supply-ripple disposition open).
CMRR AC @500 Hz: 94.5/91.0/96.3 dB PASS. CMRR DC 1.2–2.1 V fit: tt 119.3,
ff−40 113.6 PASS; **ss105 58.0 dB FAIL adopted full-range** — collapse is
CM>~1.75 V only (local slope 1.5–1.8 V = 1.8 µV/V ≈115 dB; Vos 2.32 mV @2.1 V).

## 4) D settling + trim MC — PASS ff and ss (paired seeds 101–111)
LSB re-measured nominal: 77.5 µV/code ff105, 86.0 ss105; span ff 174.6, ss 88.5 µV.
Nominal trimmed D: ff105 −114, ff−40 −60, ss105 +2, ss−40 +7 µV.
| MC trimmed | mean | sd | screen \|mean\|+3sd | max\|D\| | gate ≤500 µV |
|---|---|---|---|---|---|
| ff105 | −91.4 | 25.9 | **169.2** | 128.5 | PASS (037: 180.2) |
| ff−40 | −36.1 | 54.0 | **198.1** | 138.4 | PASS (037: 212.1) |
| ss105 | −50.3 | 25.3 | **126.1** | 73.8 | PASS (new) |
| ss−40 | −18.6 | 89.4 | **286.8** | 153.1 | PASS (new) |
Codes ff +2..+10, ss −2..+6 (within ±31). Untrimmed FAIL retained (screens
1147 ff / 877 ss; trim mandatory). Code0 sd 193.6 ff / 212.6 ss µV ≪ 0.70 mV
offset-sigma gate. Excursion nd max 1.88 V ff MC, 2.38 V ss MC (VDD3.0),
min −11 mV — PASS ≤VDD+0.3 rating.

## 5) Noise (COMPUTED folding estimate, fnoicor=1 PSD + measured A(f), as 034/037)
Chopped sampled instant 10–500 Hz OTA-ref: ss105 **4.30**, tt27 3.52, ff105
3.80 µV — **worse than 037 (3.43/3.03/3.16)**; in8 flicker WL −20% + lower
UGB folding. PSD ss105 723 nV/√Hz @100 Hz, 32.0 @fchop, flicker corner 62 kHz.
SNDR 201 mVpk: 90.4–92.1 dB OTA-ref PASS ≥85 / 78.3–80.1 SC-pin-ref (×4)
**FAIL**. SNDR 20 mVpk: 70.3–72.1 / 58.3–60.0 dB **FAIL both, retained**.
Referral freeze + PGA×8 path unchanged; kT/C not included; not tran-noise.

## 6) Slew / startup / retained FAILs
Slew SR 10–90%: tt 12.2/10.0, ss 8.8/7.8, ff−40 12.5/10.5 V/µs PASS ≥1;
1% settle ≤270 ns PASS ≤534 ns. **0.1% settle ss105 2.90 µs FAIL adopted**
(same as 037; step target 2.05 V is beyond ss usable CM, tail starves
large-signal; tt/ff 0.32/0.27 µs PASS).
Startup: out settles 1.65±10 mV by 6.9–9.3 µs, max ≤1.677 V, no latch;
nb_trim_i 1% settle 7.2–12.0 µs after enable, overshoot ≤1.48 V — POR
blanking still required. IDD final 125–130 µA.
**Retained FAILs (not relaxed):** 20 mV SNDR both referrals; SC-pin referral
201 mV; ss 0.1% settle; CMRR DC ss full-range 58 dB (CM>1.75 V); ss/ff105
UGB preferred; PSRR@fchop ss 48.8 dB exposure; untrimmed D; noise estimate
(not tran-noise) and worsened vs 037; ideal bias/Vref/decoder fixtures.

## 7) CM freeze recommendation
**Freeze CM = 1.65 V fixed** (no VDD/2 tracking): pick passes saturation,
PM preferred, D MC ff+ss at CM1.65 with smallest area and no system change
(SC vcm/vdac, output CM, PGA/ADC interfaces untouched). Usable CM range
(saturation >0, ss/3.0 V): **1.2–~1.70 V** (ss−40 zero-cross ≈1.70, ss105
≈1.76; margin at 1.65 = +37/+92 mV). Spec must state CM ≤1.70 V at ss/3.0 V;
CM=1.80 V already triode (−39/−74 mV). Alternative if noise is prioritised
over CM freeze: CM1.50+tail12+in9 (3,200 µm², margin +101/+79, PM 37.4,
noise PSD 671/28.6 nV/√Hz ss105) — explore-level only, needs full reverify
incl D deck Vin/vdac shift before adoption. Owner decision only if CM1.50
system change is wanted; engineering recommendation is CM1.65 pick above.

## 8) Before detailed F3 layout (154×97 µm, Mission039)
Schematic closed for: saturation, AC hard+PM-pref, D trim MC ff+ss, PSRR/CMRR
@500 Hz, slew 1%, startup, excursion, area/power. NOT closed: §6 retained
FAILs (owner freezes: noise referral, 20 mV/PGA, CM range spec, settle gate
disposition, PSRR@fchop disposition). Layout must re-check: tail16/L1 +
in8 finger arrays vs F3 clusters (tail/input cluster sizes changed),
nd-node cap budget at new sizes (PM ss 36.4° schematic, PEX will eat margin),
tail L1 ro/CMRR in PEX, dummy/density per F3. Real OTA bias gen + bandgap +
POR/bias_valid still not in loop. No layout/DRC/LVS done this mission.
Files: run040.py, explore040*.py, results.json, explore_results*.json,
decks/ logs/ (raw deleted, regenerable: python3 run040.py). Production HOLD.
