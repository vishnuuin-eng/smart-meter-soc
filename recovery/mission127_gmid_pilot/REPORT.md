# Mission127 — Pin-install Mosplot + pygmid pilot, GF180 holdout qualification (no push)

## Verdict
**Installed pinned and qualified as fenced cross-check oracles only. Neither replaces
our CP008 PCHIP-log evaluator for sizing signoff; ngspice still decides.**
Production HOLD, AFE not closed, 0 fully qualified. No push.

## Pins (isolated venv, Python 3.12.3)
- pygmid 1.2.12 @ `a9563980b30b84abbaf7870df05ee02aaa798654` (dreoilin/pygmid, Apache-2.0)
- mosplot 0.7.0 @ `6c4c5e164295c60a8b996f9dff8a79c64456ddaf` (medwatt/gmid, Apache-2.0)
- Full freeze in `requirements.lock.txt` (numpy 2.5.5, scipy 1.18.1, cma 4.6.0, numba 0.68.1…).
- Install note: /tmp is 512 MB — pip filled it (ENOSPC, first attempt failed, retained);
  TMPDIR/PIP_CACHE_DIR under mission dir fixes it. Venv 557 MB, excluded from ZIP.

## Exporter (original code, `src/qualify.py`)
CP008 GF180 LUT (40,986 pts, nfet/pfet_03v3 tt/ss/ff, L0.5–8 µm, Vds0.2–3.3, Vgs0.3–2.0,
W=10 µm, Vsb=0, T27, oriented magnitudes) → pygmid .pkl per device/corner
(L,VGS,VDS,VSB axes) + Mosplot .npz (length,vbs,vds,vgs; id/gm/gds/cgg/vth/vdsat).
Tables regenerable, excluded from ZIP (4.1 MB).

## Holdout qualification [M] (CP008 tolerances: ID p95 3%, gm/ID 2%, gds/ID 10%, cgg 5%, inv Vgs 10 mV)
Existing CP008 240 direct-ngspice records + fresh seed 20261229, 60 new direct-ngspice points.
Combined saturation n=258, abs-error median/p95:
| quantity | pygmid | Mosplot GmIdTable(n_gmid=200) | CP008 ours (240) |
|---|---|---|---|
| fwd gm/ID % | 0.06 / **0.47 PASS** | — (input axis) | 0.022 / 0.40 PASS |
| fwd/inv ID/W % | 3.05 / **7.40 FAIL** | 3.09 / **35.7 FAIL** | 0.15 / 2.43 PASS |
| inv Vgs mV | 0.33 / **3.57 PASS** | 0.46 / **13.3 FAIL** | 0.26 / 3.74 PASS |
| gds/ID % | — | 4.89 / **19.2 FAIL** | 0.47 / 5.22 PASS |
| cgg/W % | — | 0.046 / **1.18 PASS** | 0.026 / 0.54 PASS |
Fresh-60 alone same pattern (pygmid gm/ID p95 0.81%, ID/W 5.22%; Mosplot ID/W p95 21.4%).
Root causes: pygmid linear interpn on raw ID across steep VGS (no log); Mosplot trilinear
raw-ID on (L,vds,gmid) grid. Mosplot catastrophic outliers (max 15,371%) are all near
gm/ID peak ≈26.6 weak inversion (flat gm/ID, tiny ID — inverse ill-conditioned).
Design band gm/ID 3–15 (n=101): ID/W p95 pygmid 5.63%, Mosplot 6.03% — still FAIL 3%.

## Abstention probes [M] — both silently extrapolate/clamp raw
pygmid L=20 → 7.53, VGS=2.5 → 0.725, lookupVGS GM_ID=30 → **2426 V**.
Mosplot L=20 → number, VDS=10 → number, GM_ID=100 → NaN (only safe one).
=> `src/wrapper.py` fences device/corner, gm/ID 3–15, L, Vds, finite; cross-tool
W disagreement >5% abstains. Tests 2/2 PASS.

## Sizing A/B (design point) [M]
pfet input gm 382 µS, gm/ID 12, L2, Vds1, ID 31.83 µA:
pygmid W **214.84 µm** Vgs 0.8935; Mosplot W **213.10 µm** Vgs 0.8938;
Mission126 our evaluator W_typ 214.9 µm. Agreement 0.81% — good oracle at design points.
Timing: Mosplot lookup_scalar 4.2 µs, pygmid lookup 3.7 ms.

## Adopt / reject
- ADOPT pinned+wrapped: pygmid gm/ID + inverse-Vgs oracle; Mosplot fast table/optimizer
  candidate (optimizer itself NOT yet qualified — next pilot), cgg oracle.
- REJECT as evaluator: forward ID/W, gds/ID, any unfenced use, weak-inversion gm/ID>15 sizing.
- Limits: T27/Vsb=0 only (LUT), no noise/mismatch/flicker, fs/sf absent, pickle/npz trust
  (own-generated tables only), Mosplot optimizer + ngspice LUT-gen path untested.
Next: Mosplot optimizer one-OTA A/B vs our solver under identical ngspice verification;
log-ID interpolation patch evaluation upstream-style (own fork decision); then PGA layout.
