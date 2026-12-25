# Mission063 Batch1 — Repo audit (2026-12-25, local only, NO PUSH)

Workspace: `project/meter` under goal `edge-ai-sensor-chip-on-ihp-sg13g2`.
Production HOLD. Classifications: VERIFIED = re-measured/rehashed in this
batch; REPORTED = sync-record/checkpoint claim not independently re-fetched
from GitHub in this batch; STALE = superseded by later evidence;
NOT_QUALIFIED = not proven. No originals overwritten; patched doc copies
are in `docs/` of this batch only.

## 1. Reported heads — verification status

| repo | reported head | local evidence | status |
|---|---|---|---|
| vishnuuin-eng/smart-meter-soc | `fa6c946f05991a8519b54043de04082422fd2def` | `recovery/repo_audit_stage.muse-github-snapshot-sync.json`: 2 paths (`.gitignore`, `REPO_AUDIT_2026-12-25.md`), source `recovery/repo_audit_stage/` (both files present, 387 B + 2,543 B) | REPORTED, locally consistent; remote NOT re-fetched in this batch |
| vishnuuin-eng/ai-analog-engineer-research | `d94062dcdb71ba0ad489d43140314722df5e62fb` | same sync record, same 2 paths | REPORTED, locally consistent; remote NOT re-fetched |
| smart-meter-soc (060-062 chunk 3/3) | `93a4209d64736d8a36262d325523a82f2227808f` | `mission060_062_stage` sync record: 3 chunks/repo, 285+273+269 = 827 unique paths/repo | REPORTED |
| ai-analog-engineer-research (060-062 chunk 3/3) | `33f8ce93cc4f6a4c2c0733de0dfb98fdc67d8f70` | same | REPORTED |

Local mirrors (VERIFIED on disk):
- `project/repo/smart-meter-soc/` is NOT a git checkout (no `.git`):
  16 files, 0.13 MiB, only an old `recovery/mission/` fragment. It cannot
  verify any remote head. Do not cite it as a mirror of current main.
- `~/workspace/analog-ai-research/ai-analog-engineer-research/` IS a git
  checkout but at old head `b517d07` (REG cold C05 era), dirty
  (97 porcelain entries incl. modified mission JSONs and untracked
  bundles/reports). It does NOT contain `d94062d` as HEAD and must not be
  used to verify current AEIC main. No fetch/push done in this batch.
- Therefore `fa6c946`/`d94062d` are accepted only as REPORTED heads whose
  staged source (`repo_audit_stage/`) matches the sync record exactly.
  Remote byte size: NOT_VERIFIED (prior audit already stated this).

## 2. Inventory (VERIFIED, snapshot 2026-12-25 ~10:07 IST, post-prune)

Parallel Mission063 batches 2/3-4/5-6 were writing during this audit;
counts below are a snapshot and will drift.

| tree | files | MiB | note |
|---|---:|---:|---|
| goal tree (all) | 40,414 | 1,143.95 | after owner-approved prune 55 GiB -> 1.3 GiB (17,605 files / 53.47 GiB deleted, hashed in `PRUNE_MANIFEST_2026-12-25.tsv.gz`) |
| project/meter | 34,226 | 919.59 | largest file 12.3 MiB (`mission056_afe/raw/chain_dc20_shift_tt27.csv`); no file >100 MB |
| meter/recovery | 30,764 | 764.50 | .spice 15,233 / .log 10,471 / .md 735 / .gds 76 |
| meter/pnr | 2,705 | 59.54 | .odb/.def/.sdf pruned; resolved/metrics kept |
| meter/synth | 95 | 81.91 | generated .v 67.28 MiB |
| meter/adc | 336 | 2.87 | |
| meter/fw | 120 | 0.57 | `soc_fw.bin` 14,718 B on disk |
| meter/tb | 174 | 9.89 | |
| meter/rtl | 27 | 0.24 | |
| recovery/mission060_pga_vcm | 481 | 110.27 | logs 109.25 MiB (excluded from push, hashed) |
| recovery/mission061_bg | 408 | 0.88 | |
| recovery/mission062_layout_pex | 90 | 1.69 | .gds 6 files / 0.62 MiB |
| recovery/mission060_062_stage | 823 | 4.10 | was 827 at push; 4 `.ext` pruned since (below) |
| recovery/repo_audit_stage | 2 | 0.00 | `.gitignore` + audit md |
| AEIC local checkout (excl .git) | 1,131 | 15.92 | 70 .pyc, 2 .bundle (2.38 MiB) — stale head, see §1 |

Meter top extensions by count: .spice 15,433; .log 10,740; .json 1,462;
.txt 1,029; .py 989; .csv 957; .md 793. By size: .csv 320.99 MiB;
.log 268.33; .v 98.60; .spice 89.09; .lib 40.05; .gds 16.12 MiB.

## 3. Manifests 060-062 rehash (VERIFIED in this batch)

| manifest | entries | ok | bad | missing | classification |
|---|---:|---:|---:|---:|---|
| mission060 `MANIFEST.sha256` | 17 | 17 | 0 | 0 | PASS |
| mission061 `MANIFEST.sha256` | 33 | 32 | 0 | 1 | missing = `scripts/__pycache__/run061.cpython-312.pyc`, deleted by prune (hash in prune manifest). Regenerable bytecode; manifest should drop it, not a data loss. |
| mission062 `MANIFEST.sha256` | 101 | 89 | 0 | 12 | missing = 4 `.lyrdb` + 4 `.lvsdb` + 4 `.ext` (OTA_I055_FLAT/RC_TEST062), all deleted by owner-approved prune, all hashes present in prune manifest. Regenerable via `run_verify062.sh` / Magic recipe; DRC/LVS verdicts survive in logs + CHECKPOINT. |
| `MANIFEST_060_062.json` excluded | 166 files / 109.51 MiB | 158 rehashed ok | 0 | 8 | missing 8 = the `.lyrdb`/`.lvsdb` above; their excluded-hash == prune-hash (checked, all 8 True). |
| `MANIFEST_060_062.json` selected | 825 | — | — | — | 825 selected + CHECKPOINT + MANIFEST = 827 sync paths/repo. Stage now holds 823 because 4 selected `.ext` files were pruned from the stage copy after push. Remote still REPORTED to hold them; local stage no longer byte-identical to pushed set. |
| stage manifest copies | 3 | identical to originals | — | — | PASS |

No hash mismatches anywhere. Every "missing" is prune-explained and
hash-anchored; none is unexplained loss. Prior audit claim
"17/33/101 ok" was true pre-prune and is now STALE in exactly the
13 entries above — cite this table instead.

## 4. Hardcoded paths (VERIFIED)

Missions 060-062 (excl logs): 629 files contain `/home/hatch/` or
`~/workspace/` (4,139 hits), overwhelmingly generated `.spice` decks
embedding absolute PDK `.include` paths and absolute `blocks060.spice`
paths. Only 4 are scripts: `mission060_pga_vcm/run060.py`,
`mission061_bg/scripts/run061.py`, `mission062_layout_pex/postlayout062.py`,
`mission062_layout_pex/run_verify062.sh`.
- This batch fixes `run_verify062.sh` as a staged copy in this directory
  (env-overridable `KLAYOUT_BIN`/`PDK_ROOT`/`GF180_DRC`/`GF180_LVS`,
  relative default for the KLayout wrapper, existence checks, quoted
  vars). Original untouched.
- Deck-level absolute includes remain: decks are evidence artefacts, not
  portable sources. Regeneration via run060/run061 scripts is the
  portable path, but those two scripts + postlayout062.py still embed
  absolute PDK/tool paths — NOT fixed in this batch, listed in
  DEPENDENCY_REPRODUCIBILITY_063.md as next slice. Do not claim a fresh
  clone reproduces 060-062 without path rewriting.

## 5. Docs reconciliation (summary; patched copies in docs/)

- No top-level `README.md` and no `SUCCESS_PLAN.md` exist in meter/
  (VERIFIED by find). `docs/README.md` and `docs/SUCCESS_PLAN.md` in this
  batch are NEW staged drafts, not patches of existing files.
- `adc/ADC_SPEC.md` (2026-12-19) STALE: SNDR-offset notes superseded by
  rect-FFT correction (~91 dB processed @201 mVpk), chopping/PGAx8,
  CM<=1.70 V freeze, <=105 C gate, flicker f1 FAIL retained.
- `adc/SMART_METER_ANALOG_GATE_REGISTER.md` (5ax, 2026-12-19/20) STALE:
  DRT/LVS/PEX/chopping rows superseded by Missions 034-062 evidence.
- `synth/PPA_SOC_FULL_DLMS.md` (5y, 2026-12-18) STALE as current PPA:
  firmware then 4,364 B/8 KB, now 14,718 B with 16 KB imem + SPI overlay;
  logic ~1.03 mm2, die 3.3x3.3 mm, AFE keepout restated >=18.7k um2/OTA.
- `SOC_PLAN.md` (2026-12-17) STALE estimates (SRAM 64 KB, 8 KB ROM era).
  Retained as history; SUCCESS_PLAN draft supersedes for planning.
Originals unchanged. Parent decides whether/where staged docs land;
nothing pushed from this batch.

## 6. Honest overall classification

CONDITIONAL_PASS for audit integrity (hashes clean, gaps prune-explained),
production HOLD, chip NOT pass. Retained FAILs unchanged: flicker f1
77.6/78.8 dB, 20 mV, OTA ss105 UGB 7.84 MHz post-RC-PEX, Vcm dirty
9.4-9.8 mVpp, PGA dynamic gain/ripple pre-LPF, routing not converged
(259 viol iter4 preserved), POR42 owner-reserved, sensor/referral/
ADC-input freezes open. Repo hygiene gap: no fresh-clone reproducibility
(hardcoded deck paths, stale local AEIC checkout, non-git smart mirror).
