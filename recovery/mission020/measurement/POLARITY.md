# Mission020 measurement — pre-registered polarity, phase, units, invalidity

Status: **pre-registered before any Mission020 raw result. Zero new
simulations; synthetic traces only.** No frozen 016–019 file was edited.
This document fixes the expected sign/phase *from the frozen deck bytes*
so a future raw trace is judged against it, never the other way round.

Frozen decks inspected (read-only; the four differ only in title,
`.options seed=`, `.options temp=`, and the raw-write path):

| Deck | sha256 |
|---|---|
| `autonomy016/circuit/decks/pair_core125_s105_ff125.spice` | `00d018712c1eba50bf5558950d325e31f6840fde4307d022fda99b165c743444` |
| `autonomy016/circuit/decks/pair_core125_s109_ff125.spice` | `dcca34dd23d0be243756edaf2647539fcb4f3c649a95ec2fdec11140bb6840b3` |
| `autonomy016/circuit/decks/pair_core125_s105_ffm40.spice` | `cd21457aeef34b8366a2c400896383420dabb818b73cf2646734fc28c6746f15` |
| `autonomy016/circuit/decks/pair_core125_s109_ffm40.spice` | `470dc05f57a113701ffd263f44f16547b8bda1d86cdfea7c89b9135eb0030ae6` |

Earlier extraction arithmetic: `mission016/chopper/scripts/run016.py`
`chop_extract` (reused by autonomy016), and Mission019
`mission019/extractor/extractor.py` (read-only reference; see §6 defect).

## 1. Switching sequence in the deck

Bench (identical in all four decks):

```
Vcm vcm 0 1.65 ; Vdac vdac 0 1.65 ; Vdd vdd 0 3.6
Xota vcm n1 out vdd 0 ... ota_chop        ; inp=vcm, inn=n1
Cs ns nb1 2p ; Cd nd nb1 2p ; Cf out n1 4p ; Cl out 0 1p
S1  ns  vin  phi1 0 swmod                 ; sample: Cs left plate <- Vin
S2  ns  vcm  phi2 0 swmod                 ; transfer: Cs left plate <- Vcm
S1d nd  vdac phi1 0 swmod                 ; dummy Cd left plate <- Vdac=Vcm
S2d nd  vcm  phi2 0 swmod                 ; dummy Cd left plate <- Vcm
S3  nb1 vcm  phi1 0 swmod                 ; sample: Cs right plate <- Vcm
S4  nb1 n1   phi2 0 swmod                 ; transfer: Cs right plate -> n1 (inn)
Srst out n1  rst  0 swmod                 ; Cf short, initial only (below)
Vin vin 0 PWL(0 2.05 1220.703n 2.05 1221.703n 1.25 ... )  ; toggles every T
Vphi1 phi1 0 PULSE(0 3.3 0   2n 2n 534n 1220.7031n)
Vphi2 phi2 0 PULSE(0 3.3 610n 2n 2n 534n 1220.7031n)
Vrst rst 0 PULSE(0 3.3 0 2n 2n 40n 29.2969u)
.ic v(out)=1.65 v(n1)=1.65 v(ns)=1.65 v(nd)=1.65 v(nb1)=1.65
.tran 0.5n 1.46484e-05 0 0.5n uic
```

Period `T = 1220.7031 ns` (phi1/phi2 period; this is a half chop cycle —
Vin toggles every `T`, input chop and branch chop toggle every `T`).
Within cycle `n` (times relative to `n·T`):

- phi1 rises 0–2 ns, high until 536 ns, falls 536–538 ns (sample phase).
- phi2 rises 610–612 ns, high until 1146 ns, falls 1146–1148 ns
  (transfer phase). Non-overlap gap ≈72 ns.
- Vin is constant through both phases of a cycle; its 1 ns edge is at
  `(n+1)·T … (n+1)·T+1 ns`, after phi2 has fallen. Vin = **2.05 V in
  even cycles** (`n=0,2,4,…`), **1.25 V in odd cycles**; `Vcm = 1.65 V`,
  so `Vin − Vcm = +0.40 V` (even) / `−0.40 V` (odd).
- Input chop (`Vchop/Vchopb` PWL) transitions ≈`T−58 … T−28 ns` and
  branch chop (`Vchbr/Vchbrb`, 1.6 V logic) ≈`T+18 … T+27 ns`, i.e.
  around the cycle boundary, **after** the 1140 ns sample instant and
  early in the next phi1. During phi2 and at the sample instant both
  chops are in cycle `n`'s state: chop/chbr high in even cycles, low in
  odd cycles.
- `Srst` fires only at start-up (40 ns pulse, 29.2969 µs period >
  14.648 µs tran): Cf is reset once to `v(out)=v(n1)=1.65 V`, **not**
  per cycle. The output therefore accumulates alternating steps
  (integrator-style), it is not reset to Vcm each cycle.

Chop polarity inside `ota_chop`: input switches `Xswi1..4` connect
`inp→g1, inn→g2` when chop is high and `inn→g1, inp→g2` when chop is
low (input pair swapped). Branch switches `Xswm1..4` connect
`nd1a→nd1c, nd2a→nd2c` when chbr is high and cross
`nd1a→nd2c, nd2a→nd1c` when chbr is low (branches swapped). Each swap
alone would invert the differential signal; both together preserve it.
So in every cycle the OTA presents its normal terminal polarity
(`inp` non-inverting, `inn=n1` inverting — the only polarity for which
the Cf feedback to `n1` is negative feedback) regardless of chop state.
Chopping moves offset, not signal sign. The dummy `Cd` sees
`vdac = vcm` in phi1 and `vcm` in phi2, so it transfers no signal
charge (parasitic/offset matching only).

## 2. Ideal settled step: ΔVout = +(Cs/Cf)·(Vin − Vcm)

This is a flipped-capacitor (non-inverting) SC transfer, **not** the
conventional inverting `−Cs/Cf` stage:

- End of phi1 (sample): `ns = Vin`, `nb1 = Vcm`. Charge on the `nb1`
  plate of Cs: `Q = Cs·(Vcm − Vin)`. Cd contributes 0 (`nd = nb1 = Vcm`).
  `n1` is disconnected from `nb1`; the OTA holds `v(n1) ≈ v(inp) = Vcm`
  through Cf, so `v(out)` keeps its previous-cycle value.
- Phi2 (transfer): `ns → Vcm`, `nb1 → n1 ≈ Vcm` (virtual ground).
  Final Cs `nb1`-plate charge: `Cs·(Vcm − Vcm) = 0`. The change
  `ΔQ_Cs = +Cs·(Vin − Vcm)` must be supplied by the `nb1+n1` supernode,
  so the Cf `n1`-plate charge changes by the opposite amount:
  `Δ[Cf·(Vcm − Vout)] = −Cs·(Vin − Vcm)`, hence

  **ΔVout = +(Cs/Cf)·(Vin − Vcm) = +(2p/4p)·(±0.40 V) = ±0.20 V**,
  positive in even cycles (Vin high), negative in odd cycles.

Ideal plateaus (before residuals/offset): `vs[even] ≈ 1.85 V`,
`vs[odd] ≈ 1.65 V`, starting from the 1.65 V reset.

## 3. Pre-registered measurement definition

Identical sample arithmetic to frozen `chop_extract`, with the sign
pattern fixed by §2 (chop_extract itself used `copysign` and therefore
never tested any sign pattern):

- Sample instants: `vs[n] = v(out)` linearly interpolated at
  **`n·T + 1140 ns`, `n = 0..11`**, `T = 1220.7031 ns`
  (1140.0, 2360.7031, 3581.4062, 4802.1093, 6022.8124, 7243.5155,
  8464.2186, 9684.9217, 10905.6248, 12126.3279, 13347.0310,
  14567.7341 ns). 1140 ns is inside phi2 (ends 1146 ns), end of
  transfer, before chop/Vin transitions.
- Retained diffs: `diff[i] = vs[i+4] − vs[i+3]`, `i = 0..7`
  (first 3 diffs discarded as settling, as frozen). The first retained
  diff is the cycle-`n=4` step; `n=4` is even, Vin high, so it is
  **positive**.
- **Expected retained sign pattern: `(+1, −1, +1, −1, +1, −1, +1, −1)`.**
- Residuals: `dx[i] = (diff[i] − sign_expected[i]·0.2 V)·1e6` µV
  (8 residuals; identical to frozen `copysign` form when polarity
  passes, and undefined/rejected when it does not).
- Pair averages: `pair[j] = (dx[2j] + dx[2j+1])/2`, `j = 0..3`.
- **`D = mean(pair)` µV, signed.** A trace whose every retained step is
  `+0.200040/−0.199960 V` alternating (residual +40 µV/step) must give
  `D ≈ +40 µV`.
- Units: raw time in **seconds**, `v(out)` in **volts**, `i(vdd)` in
  amperes; D/dx/pair in **µV**. No silent rescaling: mV traces or
  ns-valued timebases are rejected by the checks in §4.

## 4. Pre-registered invalidity tests (fail-closed, D = None)

A trace/raw is INVALID (no D reported) if any of:

1. Raw header: missing/duplicate `Title/Date/Plotname/Flags/
   No. Variables/No. Points/Variables:/Values:`; `Plotname` not
   exactly `Transient Analysis`; `Flags` not real (complex rejected).
2. Variables: count ≠ `No. Variables`, indices not `0..nv−1`, duplicate
   names, missing `time` or `v(out)`, wrong type/unit (`time` must be
   type `time`, `v(...)` type `voltage`, `i(...)` type `current`).
   Variables are selected **by identity**, never by position — in the
   deck write list `i(vdd)` precedes `v(out)` (after the prepended
   `time`), and any order must extract identically.
3. Values: token count ≠ `No. Points × (No. Variables + 1)`
   (truncated/clipped or extra data), point indices not `0..np−1`,
   non-numeric or non-finite (NaN/Inf) values anywhere.
4. Timebase: not strictly increasing (reversal/duplicate), does not
   cover `t≈0` through the last sample instant 14567.7341 ns
   (missing cycles), or any gap **> 0.51 ns**. Justification: deck
   `.tran 0.5n … 0.5n` caps the output step at 0.5 ns; 0.51 ns is a
   2% tolerance for ASCII/float rounding only, not permission to
   interpolate across missing data (Mission019's 50 ns allowance is
   retired for deck-faithful traces).
5. Clipping: `v(out)` within 2 mV of either rail (0 / 3.6 V, ff
   supply in all four decks) in the settled window `3T..12T`.
6. Step magnitude: any retained `|diff|` outside `0.2 ± 0.05 V`
   (wrong unit/scale or unsettled).
7. **Polarity/phase: retained diff signs ≠ `(+,-,+,-,+,-,+,-)`.**
   Swapped polarity or one-cycle phase shift is rejected, never
   sign-flipped into a plausible D.

## 5. Ambiguity rule and why D alone cannot validate phase

If a future real raw shows the opposite sign pattern, or a pattern
matching neither §3 nor its negation, that is a **diagnostic that
BLOCKS qualification** until root-caused against the deck (chop state,
OTA terminal polarity, sample phase, deck identity). The extractor
must **never flip its expected signs to match an observed D**, and no
D from such a trace may be reported as qualified. (This supersedes
Mission019's "flip EXPECTED_SIGNS if baseline shows opposite pattern"
note for Mission020 purposes: flip only via a new pre-registration
derived from deck bytes, with the discrepancy disclosed.)

D alone cannot validate phase: the alternating ±0.2 V steps cancel in
each pair average, and the frozen `copysign` residual arithmetic is
invariant to a one-cycle phase shift when residuals are near-constant
(the same dx sequence is merely re-paired). So reproducing a stored D
(e.g. ff125 seed105 −572.86 µV) is necessary but **not sufficient** —
the sign pattern and plateau phase (§2–§3) must match independently.
Conversely the sign pattern is a strong phase check precisely because
it is fixed by Vin phase + §2 before any raw is seen.

## 6. Mission019 defect being corrected

Mission019 `extractor.py` hard-coded
`EXPECTED_SIGNS = (-1,+1,-1,+1,-1,+1,-1,+1)` from an assumed SC gain
`−Cs/Cf = −0.5`. Per §1–§2 the deck topology gives `+Cs/Cf`; `n=4`
Vin is high, so the first retained step is positive and the 019
pattern is exactly inverted. Consequence: 019 rejects a correct
+40 µV/step trace as "polarity mismatch" and would accept the
inverted trace. Mission020 `extractor020.py` implements §3; the
019 files are preserved unedited as evidence.

## 7. Deck path constraints (reported, not rewritten)

Each frozen deck hard-codes absolute paths: PDK
`.include /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice`
and `.lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice ff`,
and its `.control` writes the raw to the absolute path
`…/recovery/autonomy016/circuit/decks/pair_core125_s<seed>_<corner>.raw`
inside the frozen tree. Running a deck unchanged therefore requires
that exact PDK location and writes into the frozen directory.
Mission020 does **not** rewrite decks to avoid this; the four-deck
fake path (`fourdeck_fake.py`) exercises preparation/invocation/
file-handling with a counting fake at the simulator boundary and
reports these paths as a constraint on any future live run. A
synthetic/fake pass grants **no live authority and no qualification**.
