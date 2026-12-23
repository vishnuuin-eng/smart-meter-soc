# SM-RECOVERY-009 analog — PGA×8+chop screen + chopper E0 root cause

**Verdict: CONDITIONAL / ESTIMATED-BLOCKED for PGA closure; chopper E0 root
cause found with a measured fix direction. Sims spent 24/24 shared cap
(all failures/retries counted, see `ledger.json`). No git push, no other
dirs edited.**

Corrected budget (smrecovery008 `adc_budget.json` has invalid trailing text
and a wrong PGA gate): 20 mVpk/85 dB ⇒ total nd ≤ **0.7952707 µVrms**;
downstream 3.25/8 = 0.40625 µV; **PGA input nd ≤ 0.68368 µVrms max,
0.50 µV preferred target**.

No transistor PGA existed. Both candidates reuse the GF180 `ota_chop` +
D-bias (`bias_x`, nb=1.596 V cold) from Mission008 `typ27_D.spice`,
PDK `~/workspace/pdk/gf180mcuD`. Stationary AC/noise decks replace chop
SW switches with 100 Ω resistors (phase-0 equivalent): ngspice SW switches
are open in AC linearization — measured gain +1.0 feedthrough vs DC gain
−6.25 (sims 4–5, counted). Chopped-noise closure is therefore
**ESTIMATED** (PSD at fchop=102.4 kHz × 500 Hz brickwall, odd-harmonic
weights sum to 1 for flat PSD, plus sampled-alias term
`S_in·ENBW_gain/819.2`), **not** PSS/PNoise-proven.

## 1. Candidate A — resistive PGA (Rin 10k / Rf 80k / Cf 20p): FAIL gain

tt27: gain **6.251** at 50 Hz (−21.9% vs 8; OTA loaded gain ≈32 into the
90 kΩ feedback load, loop gain only ~3.2), BW 100 kHz, inoise@102k
21.0 nV/√Hz, chopped+alias PGA nd est **0.552 µV** (passes max 0.684,
fails preferred 0.50), total nd est 0.758 µV ⇒ SNDR20 est 85.4 dB.
Gain error is PVT-variable ⇒ rejected as-is; fixing it needs gm↑
(bias↑, power) or Rin/Rf↑ (resistor noise↑). Not pursued within cap.

## 2. Candidate B — capacitive PGA (Cs 8p / Cf 1p / Rf 100 GΩ pseudo / Cl 22p)

| corner | gain@50Hz | BW | inoise@102k | PGA nd est (chop+alias) | total nd est | SNDR20 est |
|---|---:|---:|---:|---:|---:|---:|
| tt/27/3.3 | 7.996 | 355 kHz | 15.66 nV/√Hz | 0.517 µV | 0.658 µV | 86.65 dB |
| ss/−40/3.0 | 7.992 | 355 kHz | 14.55 | 0.481 µV | 0.630 µV | 87.02 dB |
| ff/125/3.6 | 7.984 | 200 kHz | 19.49 | 0.572 µV | 0.702 µV | 86.08 dB |

- Gain accurate all corners, no peaking (max 8.000). PGA nd est passes
  max 0.684 everywhere, **fails preferred 0.50 at tt/ff** (alias term
  0.35–0.38 µV is ~half the budget; larger Cl/Cf trades area for alias).
- **Blocker — pseudo-R noise is not chopped:** Rf=100 GΩ analytic
  input-referred noise = **1.23 µVrms (40–500 Hz)**, 2.54 µV (10–500 Hz)
  ⇒ total would FAIL. Needs Rf ≥ **2.4 TΩ** for 0.25 µV (40–500 Hz), or a
  DC servo / periodic reset instead of Rf. Leakage at 125 °C unmeasured.
  Stationary inoise (unchopped, flicker+Rf) 40–500 Hz = 2.72–2.82 µV —
  chopping is mandatory, consistent with f1 FAIL.
- Tran tt, chop 102.4 kHz, +20 mV step: output mean offset **+6.28 mV**
  (≈785 µV input-referred), ripple **6.39 mVpp** pre-step / 2.75 mVpp
  post-step — chop-glitch dominated (OP systematic offset ≈1 µV).
  Step gain 7.41 (window/ripple-biased; AC gain 7.996 is the gain of
  record). Settling to 0.1% not extractable under ripple; BW-implied
  τ≈0.45 µs ⇒ ~3 µs analytic estimate only. Synchronous ADC sampling of
  ripple (fs=819.2k = 8·fchop) must be phase-managed — unmeasured.
- Headroom: 20 mVpk×8 = 160 mVpk around 1.65 V, no clipping in tran.
  **Bypass mandatory at 201 mV** (gain-8 would demand 1.61 Vpk):
  gain-1 mode (Cs=Cf=1p) 201 mV step ⇒ gain 0.942, out 1.467 V, no clip.
- Power **0.482 mW/ch** (idd 146 µA incl. bias_x; shared-bias allocation
  not separated). Area est **~16 kµm²/ch** (OTA ~4.5k + Cs/Cf MIM 6.25k
  @1.44 fF/µm² + Cl 22p MOS-cap ~4.4k + switches/routing ~1k; ~27k if
  Cl is MIM). ×1 current channel vs ×3 is an architecture decision;
  AFE is already +66 kµm² over keepout before this adder.
- First tran attempt (sims 10–11) collapsed: UIC startup + 100 GΩ DC
  path cannot recover — real design needs reset/servo startup. Rerun
  from DC OP (sims 12–13) is the data above.

**PGA verdict: ESTIMATED/BLOCKED.** Transistor candidate meets gain and
max-noise on a stationary+alias model, but preferred-noise, Rf/servo,
ripple/offset, and true chopped (cyclostationary) noise are open.
Do not claim 20 mV/85 dB closure.

## 3. Chopper E0 root cause (Mission008 raw data reused, then ablation)

Baseline reused (pair-avg µV, gate 500): ss−40 D **−24.9 PASS**,
tt27 +664.5, ff125 +724.6, ss125 +583.4, ff−40 +702.4 FAIL.
Ablations at tt27 (same deck/extractor):

| variant | pair-avg µV | reading |
|---|---:|---|
| zero-signal (vin=vcm) | **+653.5** (pair0) | signal-independent; not finite-gain/signal-settling |
| chop OFF | **+15.3** | chopping itself creates E0; unchopped integrator is clean |
| chop ron 100→1 Ω | +684.6 | switch ron not the cause |
| Cl 1p→10p | +661.0 | output-load settling not the cause |
| stiff nb=1.227 V | +654.6 | nb swing (~284 mVpp) contributes only ~10 µV |
| **bias 2×** (pb 12→24 µA) | **+157.3 PASS** | strong bias/gm dependence |
| **bias 4×** (pb 48 µA) | **−58.9 PASS** | |
| bias 4× + stiff nb 1.227 | −87.9 PASS | bias/gm is the lever, not the nb shift |
| ff125 bias 4× | **+449.9 PASS** (was +724.6) | fix holds at worst corner, margin 50 µV |
| input-only / branch-only chop | rails | INVALID ablation — single chop flips OTA polarity each cycle; counted, no conclusion drawn |

**Root cause:** per-cycle chop-transient charge/settling error at internal
nodes (ideal switches, so no charge injection in these decks — real MOS
switches will add their own term), recovered by higher bias current
(gm/slew/internal-node BW). Cold PASS was the exception because the
nb-tuned asym term cancelled E0 there, not because E0 was absent.

**Cost:** bias scaling is power. OTA+bias idd 146 µA/ch at 1×; scalable
portion ⇒ est ~0.88 mW/ch at 2×, ~1.67 mW/ch at 4× (analytic scaling,
not measured). Which bias branch (tail vs fold vs mirror) actually
matters is unseparated — a targeted gm boost may cost far less.
Unmeasured: ss125/ff−40 at 2×/4×, mismatch MC, real MOS chop switches,
nb decoupling interaction, SNDR with chop+bias (flicker closure still
ESTIMATED), PGA+chop combined.

## 4. Sim ledger (24/24)

1–3 PGA tt AC/noise parser failures (counted); 4 SW-AC feedthrough
discovery; 5 DC/AC debug; 6 resistive PGA tt valid; 7–9 cap-PGA
tt/ss/ff AC+noise; 10–11 cap-PGA tran UIC collapse; 12–13 tran rerun
valid; 14–17 chop ablation batch 1 (incl. 2 invalid); 18–21 batch 2;
22 bias2× tt; 23 bias4× ff125; 24 bias4×+stiff-nb discriminator.
Full ledger in `ledger.json`; decks/logs in `decks/`, `logs/`;
machine-readable results in `results.json`; runner
`scripts/run_screen.py` (hard cap enforced).

## 5. Next (decision order)

1. Bias-branch separation (tail-only vs fold-only boost) + ss125/ff−40
   corners at minimum passing bias; power/area book-keeping vs AFE.
2. PGA DC strategy: servo or reset replacing pseudo-R (noise+startup),
   ripple sampling-phase plan, then PSS/PNoise or long tran-noise for
   true chopped nd vs 0.50/0.684.
3. Real MOS chop switches + mismatch MC for both PGA and integrator.
4. Owner: is 20 mV/85 dB hard spec, PGA on current channel only or ×3,
   and AFE keepout disposition — PGA adder lands on an already-overflowing
   strip.
