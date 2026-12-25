# Repo audit 2026-12-25

Owner request: audit size/limits/hashes/manifests/missing files, do necessary steps.

## Remote heads verified
- vishnuuin-eng/smart-meter-soc main `93a4209d64736d8a36262d325523a82f2227808f` (Missions 060-062 chunk 3/3)
- vishnuuin-eng/ai-analog-engineer-research main `33f8ce93cc4f6a4c2c0733de0dfb98fdc67d8f70` (chunk 3/3)
- GitHub search API returned no repo-size field; remote byte size NOT verified here. Do not cite a remote size from this audit.

## Limits (policy used)
- GitHub single file 100 MB; repo soft limit ~1 GB (hard ~5 GB); snapshot push connector: max 2,000 files / 16 MiB UTF-8 per push, hence chunked pushes.
- Policy: push code, decks, scripts, results, docs, manifests, hashes. Keep huge raw decks/logs/GDS/PnR databases local, regenerable from pushed scripts, fingerprinted by SHA-256 in manifests.

## Local sizes (not remote)
- Local smart-meter mirror: 13,269 files, 21,514 MiB — dominated by PnR raw databases (.odb 7,469 MiB, .log 3,286, .rpt 3,110, generated .v 2,907, .def 2,362, .sdf 1,352). These are local raw artefacts, NOT pushed. Largest single local file 51.9 MiB (<100 MB but must still not be pushed).
- Local AEIC research checkout: 1,131 files, 15.9 MiB, no file >5 MB; 70 .pyc present locally (ignored, not needed).

## Manifests / hashes verified
- mission060_pga_vcm MANIFEST.sha256: 17 ok / 0 bad / 0 missing
- mission061_bg MANIFEST.sha256: 33 ok / 0 bad / 0 missing
- mission062_layout_pex MANIFEST.sha256: 101 ok / 0 bad / 0 missing
- MANIFEST_060_062.json: selected 825, excluded 166 files / 109.5 MiB, every excluded entry carries a 64-char SHA-256. Hashes ARE pushed; raw excluded files are not.
- Stage pushed: 827 text files, 4.17 MiB, largest 102 KiB. Sync record: 6 entries (3 chunks x 2 repos, 285+273+269 paths each repo), heads match remote.

## Gaps found and fixed in this audit push
1. smart-meter-soc had NO .gitignore on remote -> added (raw EDA artefacts, PnR runs, sync records).
2. ai-analog-engineer-research .gitignore was minimal (pycache/venv/pyc) -> extended to same raw-artefact rules.
3. This audit record added to both repos.

## Remaining risks / not done
- Local disk: raw artefacts accumulate (project tree tens of GB). Prune/rotate old PnR runs locally under manifest; never solve by pushing raw to GitHub.
- Remote repo byte size unverified via available API; recheck in GitHub Settings > General if exact size needed.
- Older missions' manifests were spot-audited (060-062 full), not every historical manifest re-hashed in this audit.
