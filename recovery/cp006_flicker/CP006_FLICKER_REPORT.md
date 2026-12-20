# CP006 — Flicker validation (independent re-check of CP005)

Date 2026-12-20. Resume f590057. Scope: validate CP005 flicker FAIL,
inspect GF180 PDK noise model, check SC noise transfer derivation,
corner/temp sensitivity, input-device alternatives (size/type/current)
with predicted SNDR/power/area/uncertainty. Retained: 85 dB provisional
qualification, 1-bit 2nd-order, 201 mVpk / 500 Hz after CIC+droop;
20 mVpk FAIL retained; no re-spec, no chopping, no multibit, no
silicon correlation claim. Supply-noise, comparator-noise and Int2
standalone anomaly remain unresolved per CP005 (Int2 flicker bounded
below, §3). No RTL modified, no routing, no push.

Tools: ngspice-42, GF180MCU PDK `gf180mcuD/libs.tech/ngspice`
(`design.ngspice`, `sm141064.ngspice`), `adc/bias_gen.spice` +
`adc/ota_fc_v3.spice` read-only; variants are generated copies in
`decks/`. Scripts: `cp006_spice.py` (~70 decks, ~50 s),
`cp006_transfer.py` (derivation checks + ND budget + CP004 behavioural
prediction, ~70 s). Results: `cp006_spice_results.json`,
`cp006_transfer_results.json`, logs in `logs/`, decks in `decks/`
(SC/AC raws deleted for size, regenerable by rerunning the script).
Measured = ngspice spectra/settling; SNDR = estimate (analytic ND
budget and/or CP004 `simulate()` M=32 paired seed 20261224, same
harness as CP005). No transistor-level SNDR FFT.

## Verdict

**CP005 flicker FAIL confirmed, with two material corrections and one
new mitigation path that CP005 did not identify:**

1. Baseline reproduces exactly: e_w=15.67 nV/√Hz, e_n(100 Hz)=
   385 nV/√Hz tt. Direct integration of the measured spectrum gives
   in-band (25–500 Hz) e_n=6.55 µVrms, flicker ND=13.09 µVrms
   input-referred (CP005: 13.36, +2% from its K·ln fit, §2).
   Predicted SNDR @201 mV = 80.5 dB median, 0/32 (CP005: 80.15).
   20 mV: 60.5 dB, 0/32 — FAIL retained.
2. **CP005 used the PDK default flicker corner.** `design.ngspice`
   sets `fnoicor=0` (as-extracted); the PDK also provides
   `fnoicor=1` (worst-case). At `fnoicor=1` flicker ND = 43.3 µVrms
   tt (46.1 ss), predicted SNDR ≈70.3 dB @201 mV. Which corner
   represents silicon is unknown — no silicon correlation — so the
   CP005 number is a *typical-model* estimate, not a worst case.
   Any disposition must state which corner it is sized against.
3. **The input pair is not the dominant flicker source.** Single-device
   measurement: input PFET (120/2, 48 µA) in-band e_n=1.25 µVrms,
   pair √2× = 1.77 µV of the OTA total 6.55 µV. Constant-current
   group-scaling probes attribute the rest almost entirely to the
   **NMOS fold current sources** (mnf1/2, 50/2, 60 µA/side):
   fold W&L×2 (area ×4) → flicker ND 13.09→7.20 µV; fold W&L×4
   (area ×16) → 4.98 µV. Cascode, mirror-load, tail and bias-gen
   scaling change flicker ND by ≤0.3 µV (bias-gen: ideal-bias deck
   in-band e_n identical, 6.55 µV). CP005's "K must fall ×12"
   framing via input-pair area was therefore misdirected: enlarging
   the input pair only helps by raising gm_in (referring fold noise
   down), and input W×4 alone still fails (85.0 dB median, 16/32)
   while breaking SC settling (§5).

**Mitigation candidate (owner decision, not implemented):** fold
W&L×4 alone (mnf 50/2→200/8 per side, same W/L, same current) predicts
87.4 dB median / 32/32 @201 mV tt, 87.1 dB / 29/32 ss, at +0.024 mW
per OTA (bias-ref mismatch, §5) and OTA gate area 2240→5240 µm²,
with SC settling unchanged. It does **not** survive `fnoicor=1`
(78.5 dB). Adding input W×2 (settling error ~1–3 mV, §5) predicts
89.9 dB tt but still fails `fnoicor=1` (81.5 dB analytic). No sizing
variant tested reaches 85 dB at the worst-case flicker corner;
that disposition remains owner-gated (model-corner policy vs
architecture vs re-spec — none taken here).

## 1. PDK noise model inspection

`sm141064.ngspice`: BSIM4 level=54, version=4.5, `fnoimod=1`
(unified flicker), `tnoimod=0`, `ef=0.95` for 03v3 devices. There
are no SPICE3 `kf/af` parameters; flicker is set by NOIA/NOIB/NOIC
in `.lib noise_corner`, shared by all process corners
(typical/ss/ff include the same `noise_corner`; corners change
Vth/tox/mobility only, so corner flicker spread comes through the
operating point, not noise parameters):

| device | NOIA fnoicor=0 | NOIA fnoicor=1 | NOIB | NOIC 0→1 |
|---|---|---|---|---|
| nfet_03v3 | 3.2e41 | 3.5e42 (×10.9) | 1.2e20 | 6.0e8 → same |
| pfet_03v3 | 3.2e41 | 4.0e42 (×12.5) | 1.8e20 | 3.0e9 → 6.0e9 |
| nfet_06v0 | 2.0e41 | 8.0e41 (×4) | 1.0e25 | 5.0e8 → 2.0e9 |
| pfet_06v0 | 6.0e40 | 2.0e43 (×333) | 1.6e25 | 1.05e9 → same |

Observations: (i) nfet/pfet 03v3 NOIA are identical as-extracted —
suspicious of a shared/placeholder extraction; device-type flicker
ranking from this PDK should be treated as low-confidence.
(ii) The worst-case corner is a large, PDK-sanctioned uncertainty
(×11–12.5 in NOIA for 03v3), dwarfing corner/temp spread (§4).
(iii) Measured spectral slope ef_fit=0.964 (fit 20–2000 Hz), close
to model ef=0.95, not 1.0 as CP005's K/f fit assumed.

## 2. Baseline reproduction and fit audit

Follower CL=1 pF, Ibias=12 µA, `.noise` 10 Hz–100 MHz (same TB as
CP005): tt e_w=15.67 nV/√Hz, e_n(100 Hz)=385, e_n(1 kHz)=128,
onoise_total and Idd=156 µA reproduce CP005. Fit
e_n²=e_w²+K/f^ef: K=1.26e-11, ef=0.964, corner 76.6 kHz
(CP005 ef=1 fit: K=1.54e-11, corner 62.8 kHz — same spectrum,
different parameterisation). Direct spectral integration
25–500 Hz: e_n=6.55 µVrms vs CP005 fit-based 6.68 µVrms
(13.36/2); flicker ND 13.09 vs 13.36 µVrms. CP005 flicker ND is
confirmed within 2%; its K/corner should not be reused with ef≠1
formulas.

CP004 flicker normalisation audit: record-normalised 1/f sequence
(N=65536 @819.2 kHz) in-band RMS fraction recomputed = 0.547
(CP005 used 0.537, −1.8% in flicker_rms_uv, negligible).
Flicker aliasing through H_dx (CP005 alias10k H values, K/f^ef
PSD): alias ND=0.41 µVrms, 0.1% of in-band flicker variance —
negligible, CP005's direct-band treatment stands.

## 3. SC noise transfer derivation check

Charge conservation at the nb1/n1 supernode (vcm=0 reference;
phi1 end nb1=0, n1=e1; phi2 end Cs/Cd tops=0, n1=e2; e = OTA
input-referred noise in series with inp):

  dx = [Cs·vin + Cd·vdac + (Cs+Cd+Cf)·e2 − Cf·e1]/Cf
     = a·vin + b·vdac + NG·e2 − e1,   NG=(Cs+Cd+Cf)/Cf

Verified numerically to 1.8e-15 over random caps/voltages
(`cp006_transfer.py`). Slow noise e1=e2=e ⇒ dx=(NG−1)·e.
Int1: NG=2, H=1.0, input-referred (NG−1)/a1=2.0× — CP005's
factor 2.0 and H_dx→1 low-frequency measurement are correct.
White-noise differencing (NG·e2−e1, lag-1 ≈−0.5) is consistent
with CP005's PWL result; not re-measured here.

Int2: NG=1.5, H2=0.5 at dx2. Loop transfer in-band
Y/N2 ≈ jωT/(a1·a2) (CP005 quoted 2πf/(fs·a1)=0.0035 @225 Hz,
missing 1/a2 and H2; correct combined factor 0.0069 @225 Hz).
Integrated Int2 flicker ND = 0.043 µVrms — negligible either way.
Behavioural replica-loop injection of base-OTA flicker at dx2:
ND 0.513 vs 0.480 µVrms without (quantisation floor), consistent.
Int2 flicker is closed as negligible; the CP005 Int2 standalone
zero-injection anomaly remains unresolved (not a flicker issue).

## 4. Corner / temperature / flicker-corner sensitivity (base OTA)

| case | e_w nV/√Hz | e_n@100Hz | flicker ND µV | pred. SNDR@201 |
|---|---|---|---|---|
| tt 27 °C | 15.67 | 385 | 13.09 | 80.5 dB, 0/32 |
| ss | 16.26 | 410 | 13.94 | 80.0, 0/32 |
| ff | 15.10 | 361 | 12.26 | 80.9 (analytic) |
| tt −40 °C | 13.16 | 374 | 12.72 | 80.7 (analytic) |
| tt 85 °C | 17.84 | 394 | 13.40 | 80.2 (analytic) |
| tt 125 °C | 19.34 | 400 | 13.61 | 80.0, 0/32 |
| tt fnoicor=1 | 20.8* | 1274 | 43.29 | 70.3, 0/32 |
| ss fnoicor=1 | 21.8* | 1356 | 46.10 | 69.7 (analytic) |
| ff fnoicor=1 | 19.8* | 1193 | 40.54 | 70.9 (analytic) |

*e_w extraction contaminated by flicker tail at fnoicor=1
(corner ~500 kHz); white ND there is an upper bound.
Process corner spread ±6% in flicker ND, temperature −3%/+4%
(−40…125 °C; white noise is the temp-sensitive term, e_w
13.2→19.3 nV/√Hz). The dominant uncertainty is the flicker
model corner: ×3.3 in ND. 20 mVpk fails in every case
(60.5 dB tt, 50.2 dB fnoicor=1).

## 5. Alternatives (all tt 27 °C unless noted; SNDR estimate)

ND budget: white ND = 2.72·(e_w/15.67) µV (CP005 alias sum, H_dx
shape assumed unchanged), kT/C 2.24 µV, residual 0.57 µV.
85 dB @201 mV requires total ND ≤7.99 µVrms. Power = OTA+bias_gen
per integrator (base 0.515 mW); area = OTA gate area (base
2240 µm²; layout area will be larger). SC settling = cycling
Int1, alternating ±0.4 V vin, dx error at phi2 end (ideal
|dx|=200 mV; base −52/−90 µV).

### Input-pair sizing (PFET 03v3, Id=48 µA/side fixed)

| variant | flickND µV | SNDR@201 analytic | SC dx err | area µm² |
|---|---|---|---|---|
| base 120/2 | 13.09 | 80.4 | −0.05/−0.09 mV | 2240 |
| W×2 (240/2) | 9.62 | 83.0 | −1.8/−3.3 mV | 2720 |
| W×4 (480/2) | 7.48 | 85.0 (behav. 85.0, 16/32) | −17/−27 mV | 3680 |
| W×8 (960/2) | 6.19 | 86.4 | −98/−157 mV | 5600 |
| W×16 | 5.40 | 87.4 | — (unstable class) | 9440 |
| L×2 (120/4) | 18.42 | 77.5 | — | 2720 |
| L×4 (120/8) | 26.56 | 74.4 | — | 3680 |
| W×2L×2 (240/4) | 13.07 | 80.4 | −1.8/−3.3 mV class | 3680 |
| W×4L×2 (480/4) | 9.65 | 82.9 | — | 5600 |

Input enlargement works only through gm_in↑ (fold noise referred
down); area at constant W/L (W×2L×2) gives nothing because gm_in
and the dominant fold source are unchanged, and L-only enlargement
hurts (gm_in↓). W≥×2 degrades SC settling badly — gate cap at the
virtual node (≈1 pF base, ×2/×4 with W) against Cf=4 pF; W×4
output rings/saturates in the cycling TB (phi2-end out ≈0.27/0.11 V
vs 1.85/1.45 V expected). Input sizing is not drop-in; it needs
stability/settling re-design and re-qualification.

### Device type (single device, Id=48 µA, in-band e_n)

| device 120/2 | gm µS | e_w nV/√Hz | in-band e_n µV |
|---|---|---|---|
| pfet_03v3 (base) | 382 | 6.19 | 1.25 |
| nfet_03v3 | 675 | 4.66 | 1.67 |
| pfet_06v0 | 332 | 6.62 | 1.45 |
| nfet_06v0 | 638 | 4.52 | 2.10 |

NMOS input would need a topology change (not evaluated as a
circuit) and its device flicker e_n is worse despite higher gm;
06v0 devices are worse at same size (thicker tox) despite lower
NOIA. In-circuit pfet_06v0 input: flickND 15.09 µV (worse);
pfet_06v0 W×4: 8.48 µV. No device-type win in this PDK model —
consistent with the identical-NOIA caveat in §1. Note single-device
L×4 (120/8) e_n improves (pfet 0.82 µV) while in-circuit L-only
worsens: the circuit result is gm_referral-dominated, the device
result is not. This inversion is the clearest sign the input pair
is not the limiter.

### Bias current (all OTA currents scale with Ibias)

| Ibias | flickND µV | SNDR@201 behav. | power/OTA |
|---|---|---|---|
| 6 µA | 11.60 | 81.2, 0/32 | 0.261 mW |
| 12 µA (base) | 13.09 | 80.5, 0/32 | 0.515 mW |
| 24 µA | 11.66 | 81.5, 0/32 | 0.946 mW |
| 48 µA | 11.28 | 81.4 (analytic) | 1.462 mW, bias replica out of range (BW 10 MHz) |

Current is a weak lever (flicker ND −11% for ×2 power; non-monotonic
at low current because fold Vgsteff falls). Not a fix.

### Fold-source sizing (constant W/L, constant current) — new

| variant | mnf/side | flickND µV | SNDR@201 | power | area | SC dx err |
|---|---|---|---|---|---|---|
| base | 50/2 | 13.09 | 80.5, 0/32 | 0.515 | 2240 | −52/−90 µV |
| foldWL2 | 100/4 | 7.20 | 85.1, 18/32 | 0.531 | 2840 | −44/−70 µV |
| foldWL4 | 200/8 | 4.98 | 87.4, 32/32 | 0.539 | 5240 | −46/−65 µV |
| foldWL8 | 400/16 | 4.35 | 88.1 analytic | 0.546 | 14840 | −76/+1 µV |
| inW2+foldWL4 | 200/8 | 3.44 | 89.9, 32/32 | 0.539 | 5720 | −1.7/−2.6 mV |
| inW4+foldWL4 | 200/8 | 2.53 | 91.5, 32/32 | 0.539 | 6680 | −16/−24 mV |

foldWL4 corners: ss flickND 5.33 µV → 87.1 dB, 29/32; ff 4.67 µV;
125 °C 5.28 µV → 86.6 dB analytic; ss SC settling −185/+178 µV.
**fnoicor=1: foldWL4 flickND 16.75 µV → 78.5 dB, 0/32;
inW2+foldWL4 11.56 µV → 81.5 dB analytic. Worst-case flicker
corner defeats all sizing variants tested.**
Caveats: (i) foldWL decks keep the bias_gen reference diode at
10/2 while mnf L grows — mirror λ mismatch raises Idd
156→163 µA (+4.5% power); a real change must scale the reference
(and re-check headroom/offset/mismatch — larger fold area should
improve fold mismatch contribution, not measured here).
(ii) Gate area only; nd1/nd2 junction+overlap cap grows with fold
W (200 µm/side at WL4) — layout parasitics and cascode-node pole
not evaluated. (iii) White ND assumed H_dx-invariant; foldWL4
follower BW unchanged (28 MHz) and e_w 15.32 nV/√Hz, so this is
reasonable, but alias-summed white was not re-measured per variant.
(iv) Same OTA is used for Int2; applying foldWL4 there is optional
(Int2 flicker negligible) but common-cell reuse may force it —
area/power ×2 integrators ×3 channels if so: +0.024 mW×6 =
+0.14 mW on the cited 4.77 mW AFE, gate area +3000 µm²×6 =
0.018 mm² vs 0.33 mm² keepout. Estimates only.

## 6. Uncertainty summary

- Flicker model corner (fnoicor): ND ×3.3 — dominant, unresolved,
  no silicon data. CP005/CP006 headline numbers are as-extracted
  (typical-model) only.
- PDK NOIA identical for n/p 03v3: device-type ranking unreliable.
- SNDR predictions are estimates via CP004 behavioural harness
  (paired M=32; median standard error ~0.3 dB class) + analytic ND;
  white alias shape assumed variant-invariant; settling errors of
  input-enlarged variants are not in the behavioural model, so
  their predicted SNDR is optimistic/invalid as drop-in.
- Corner/temp: flicker ND −6%/+6% (ff/ss), −3%/+4% (−40/125 °C).
- Unresolved from CP005, unchanged: supply noise (divider on VDD,
  ~1.0× input-referred, no spectrum — could rival flicker),
  comparator input-referred noise/metastability (behavioural only),
  Int2 standalone zero-injection anomaly, bandgap bias-noise
  modulation. 20 mVpk FAIL in all cases (best variant 71.5 dB).

## 7. Disposition requested (no action taken)

CP005 FAIL stands at the as-extracted model corner and is far
worse at the PDK worst-case flicker corner. Options for owner:
(a) approve fold-source resizing (foldWL4 class) as a bounded
design change with bias-ref scaling + offset/mismatch/headroom/
layout-parasitic re-qualification — predicted 87.4 dB tt / 87.1 ss
as-extracted, still FAIL at fnoicor=1; (b) decide flicker-corner
policy (size to as-extracted vs worst-case) — if worst-case is
required, no sizing variant here closes 85 dB and the decision
returns to architecture/re-spec, both excluded from CP006 scope;
(c) seek PDK/silicon flicker correlation data before sizing.
85 dB provisional qualification is retained unrelaxed; ADC not
closed.
