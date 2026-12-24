# Mission037B — D_signalflow redraw at FC-mid sizes (floorplan only)

No DRC/LVS/sim, no dummy fill, no zip/push. Owner pick D_signalflow (035:
168.4x155 um, 26,102 um2, empty 39.5%, clean029 sizes, no aux blocks) redrawn
at FC-mid with chop switches, trim DAC, bias share, comp-cap allowance included.

FC-mid (mission036 deck `3_fc_mid`, Wunit=10 um): TAIL m6 L2, INP m10/side L2,
FOLD m8/side L6, NCASC m3/side L4, PMIR m4/side L2, PCASC m16/side L3.
Gate-area sum 2,840 um2 + bias refs (mbpr/mbbias m1, mbnr m2 L6) 140 = 2,980,
consistent with stated gate+bias 3,100 um2.

Model identical to 035: finger pitch = L+2.6 um, segment w = nf*pitch+3.4
(tap/dummy overhead), segment h=17 um, 4 um x-gap, 6 um routing channel.
Aux allowances (stated, not laid out): BIAS 2x15x17, TRIM 2x17x17,
CHOP 2x20x17 (input+branch TG clusters), CAP 48x26 comp-cap allowance.
Aux split into mirrored halves so every band is symmetric about the common axis.
Route = weighted Manhattan centroid estimate over 16 nets incl. aux
(more nets than 035 — route numbers not comparable to 035's 1,535).

Search note: greedy shelf packing over split configs x target widths reached
19,045 um2 min area but broke mirror symmetry (INP sym err up to 52 um), so
final variants are hand-built symmetric bands; all matched-pair segment
centroids mirror about the axis with 0.0 um error in all three.

| Variant | W x H um | Area um2 | vs D035 | Aspect | Empty | Route est um |
|---|---:|---:|---:|---:|---:|---:|
| D035 baseline (no aux) | 168.4x155 | 26,102 | — | 1.09 | 39.5% | 1,535* |
| D1_tall (faithful) | 163.2x141 | 23,011 | -12% | 1.16 | 45.5% | 1,383 |
| D2_compact | 197.8x95 | 18,791 | -28% | 2.08 | 33.9% | 734 |
| **D3_medium (pick)** | **165.6x118** | **19,541** | **-25%** | **1.40** | **35.2%** | **1,284** |

*035 route metric had fewer nets; do not compare directly.

## Variants (north=VDD/PMOS up, south=VSS/NMOS down)

- **D1_tall** — strict D stack: BIAS/PMIR/TAIL north, PCASC x2 bands (CAP
  centred in second), CHOP+INP, TRIM+NCASC, FOLD ABBA x4 south. nd1c/nd2c
  vertical INP->NCASC->FOLD on axis, shortest/symmetric. Cost: 6 bands ->
  channel + raggedness empty 45.5%.
- **D2_compact** — 4 bands, min area and route. INP pair split around
  CHOP/NCASC centre (common-centroid about axis but wide pair separation,
  gradient risk), FOLD x2 segments. Aspect 2.08 departs from D's near-square.
- **D3_medium (pick)** — 5 bands, +4.0% area vs D2 but aspect 1.40 close to D
  intent, INP and FOLD contiguous ABBA x4 (a1 b1 b2 a2), PCASC a1/b1 flank
  centred CAP, PCASC b2/a2 flank NCASC so na/out nodes are short, CHOP flanks
  INP, TRIM/BIAS mirrored halves on north band. Tradeoff: PCASC pair-2 band
  sits south of INP (still north of FOLD) — VDD reaches it via side rails;
  TRIM on north band means trim-to-FOLD bias line runs the block height
  (DC line, acceptable at floorplan level, to confirm in detailed layout).

Matching held in all: ABBA input/fold (x4 segments in D1/D3, ABBA fingers
inside x2 segments in D2), mirrored segments 0.0 um sym err, PMOS north/VDD,
NMOS south/VSS, NCASC centred on axis so nd1c/nd2c symmetric and short to
INP above / FOLD below. Empty % is mostly 6 um channels + shelf raggedness,
not dead silicon; shrinking further needs routing-over-array / narrower
channels, to be proven in detailed layout.

Files: `floorplan037.json` (placed segments per variant), `floorplan037.py`
(model+search), `variants037.py` (variant builder+SVG), SVGs
`floorplan037_D{1_tall,2_compact,3_medium}.svg` here and in `~/workspace/`.
Next (separate task): detailed layout of D3 (or D2 if owner prefers min area),
then DRC/LVS/PEX/post-layout. No checks run here per instruction.
