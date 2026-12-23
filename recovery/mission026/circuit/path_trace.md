# Mission026 — current-path trace pos/neg/zero/full/disabled, both chop phases

Offline static trace, 0 sims. Currents nominal [P] from mission025
(256 nA/unit source, 1/16 mirror ⇒ 16 nA/unit output); none measured in
this mission. Machine-readable version: `path_trace.json`.

## Topology recap [M decks + candidate]

```
vdd ─ Xref_p (diode m16) ─ pb_trim_p ─ gates of Xtr_u0..30 (PFET units)
              │ 4.096µA nom        └─ Xref_off (dis_trim_b)
              └ Xref_sink (gate nb_trim_i, ideal fixture only, INELIGIBLE)
vdd ─ Xtr_u<k> ─ tru<k> ─ Xtr_swL/R/D<k> (sel) ─ tr_busL/R/D
tr_busX ─ Xtr_mirX_in (diode m16) ─ vss ;  Xtr_clX clamp to vss
Xtr_mirL_out: nd1c ─(gate tr_busL)─ vss   (sinks from nd1c)
Xtr_mirR_out: nd2c ─(gate tr_busR)─ vss   (sinks from nd2c)
Xtr_mirD_out: vss  ─(gate tr_busD)─ vss   (dummy, Vds=0, no current)
```

OTA side [M parent]: `Xmnc1 na nb_cascn nd1c nd1c`, `Xmnc2 out nb_cascn
nd2c nd2c`; bridge `Xswm1n nd1a chbr nd1c`, `Xswm2n nd1a chbr_b nd2c`,
`Xswm3n nd2a chbr nd2c`, `Xswm4n nd2a chbr_b nd1c`. Trim injection is
**downstream of the bridge demodulator**, so trim is DC in the
demodulated domain in both phases (mission025 A4 sign derivation:
sink at nd1c ⇒ Xmnc1 current up ⇒ Xmpc1/Xmpc2 mirror pushes `out` up;
sink at nd2c ⇒ Xmnc2 sinks `out` down; ΔD = s·c·16nA/gm_in, s = ±1
extraction convention [U], measured at calibration).

## Both phases (static, transitions not traced)

| | Phase A | Phase B |
|---|---|---|
| chop / chop_b | 3.6 / 0 | 0 / 3.6 |
| chbr / chbr_b | 1.6 / 0 [M deck amplitude] | 0 / 1.6 |
| Input TG | g1=inp (Xswi1n/p on), g2=inn (Xswi3n/p on) | g1=inn (Xswi2n/p on), g2=inp (Xswi4n/p on) |
| Bridge on | Xswm1n: nd1a→nd1c, Xswm3n: nd2a→nd2c | Xswm2n: nd1a→nd2c, Xswm4n: nd2a→nd1c (crossed) |
| nd1c fed from | nd1a side (Xmp1/Xmnf1) | nd2a side (Xmp2/Xmnf2) |
| nd2c fed from | nd2a side | nd1a side |
| Trim sink effect | nd1c sink ⇒ out up; nd2c sink ⇒ out down | **same** (post-demod injection) |

Chop/bridge PWL edges in the parents have offsets/dead-time (chop ~30 ns
ramps, chbr ~2 ns, delayed vs chop [M deck]); this trace covers the two
settled phases only. Ripple/excursion/settling are unmeasured [U] and
need future bounded sims.

## State paths

### Positive, code +14 (in ff125/ffm40 codep14 decks)
- selL0..13=3.6, selD14..30=3.6, selR*=0; clampR=3.6, clampL=clampD=0,
  dis_trim_b=3.6 (Xref_off off).
- 14 units: vdd→Xtr_u0..13→tru→Xtr_swL→tr_busL = 14×256 nA = **3.584 µA**
  into diode Xtr_mirL_in→vss; Xtr_mirL_out sinks **224 nA from nd1c**→vss.
- 17 units to dummy: tr_busD 4.352 µA into Xtr_mirD_in; Xtr_mirD_out
  drain=vss, no current. R bus: 0 units, Xtr_clR holds tr_busR=vss,
  Xtr_mirR_out off (leakage only [U], budget ≤2 nA differential ff125
  [P/U] mission025).
- KCL nd1c (both phases): I_Xmnc1 increases 1:1 by 224 nA first-order,
  bridge current unchanged first-order; `out` pushed up [E, mission025].
  Phase A the extra current is supplied via nd1a side, phase B via nd2a
  side — demodulated sign unchanged.
- Supply: 7.936 µA/OTA units + 4.096 µA shared ref, code-independent [P].

### Negative, code −14 (controls defined; no deck at −14 in this mission)
Mirror image: selR0..13=3.6, selD14..30=3.6, clampL=3.6. tr_busR
3.584 µA, Xtr_mirR_out sinks 224 nA from nd2c, `out` pulled down in both
phases; L bus clamped/off; dummy 4.352 µA.

### Zero, code 0 (in ff125/ffm40 code0 decks)
selD0..30=3.6, selL/R=0; clampL=clampR=3.6, clampD=0, dis_trim_b=3.6.
All 31 units → tr_busD 7.936 µA → Xtr_mirD_in; L/R buses clamped to vss,
both outputs off (leakage only [U]). No intended nd1c/nd2c sink in
either phase; residual = off-leakage + mismatch [U]. This is the
calibration D0 state and the INVALID-forced state.

### Full scale +31 / −31 (controls defined; no deck)
+31: selL all on, clampR=clampD=3.6; tr_busL 7.936 µA, sink nd1c
496 nA, dummy bus empty+clamped, R clamped/off. −31 symmetric on
nd2c. Largest nd1c/nd2c perturbation: Δnd ≈ 496 nA/gm_Xmnc ≈ 0.6–1.7 mV
[E mission025], output saturation headroom first-order OK [E/U];
fold excursion/ripple at full code unmeasured [U].

### Disabled / reset (controls defined; NOT in decks, fixture conflict)
en_trim=0: dis_trim_b=0 ⇒ Xref_off pulls pb_trim_p→vdd, all PFET units
off; clampL=clampR=clampD=3.6 (all buses vss, outputs off); selD all on,
selL/R off. Intended supply ≈ leakage only, untrimmed OTA behaviour.
**Gap:** requires real generator to pull nb_trim_i→vss simultaneously;
the ideal fixture instead keeps Xref_sink on and would fight Xref_off
(see nb_trim_i_trace.md). Disabled/reset path is therefore specified
but not represented by a simulatable deck in this mission.
