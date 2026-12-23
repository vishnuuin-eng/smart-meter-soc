# Mission 022 — Provenance (workstream C, offline, 0 sims)

Date: 2026-12-23 (IST). Scope: verify the Mission 021 repository heads
from the local stage sync record, confirm the local `mission021/` tree
is the tree those heads carry, and record the head chain behind it.
No push, no ZIP, zero simulations, frozen trees untouched.

## Mission 021 heads: VERIFIED against the local sync record

Source: `recovery/mission021_stage.muse-github-snapshot-sync.json`
(sha256 `7c6c662ee5278c4b7b2b853f620401190faac602221fbc6649590e8a4edaa7d9`),
read directly on 2026-12-23. Both entries name owner `vishnuuin-eng`,
branch `main`, source dir
`…/project/meter/recovery/mission021_stage`, and the same 17
`recovery/mission021/…` paths:

| Repo | Head (full SHA from sync record) | Short | Paths |
|---|---|---|---:|
| `smart-meter-soc` | `dcf8a56b652736a2ebeb14818d498ca465eec48d` | `dcf8a56` | 17 |
| `ai-analog-engineer-research` | `5491993c7b738b5afac5c7d777a8163e743fc4c5` | `5491993` | 17 |

These match the heads stated for Mission 022 workstream C
(smart `dcf8a56`, AEIC `5491993`) exactly, prefix-for-prefix against
the full SHAs above.

**Limit, stated plainly:** this verification is against the local
snapshot-sync record only. The remote GitHub heads were **not**
re-queried via the GitHub connector in this workstream (the task
allowed local sync files, connector only if needed). If the
coordinator needs remote confirmation that `main` still points at
these SHAs, that is a separate connector `list_commits` check —
nothing here proves no later commit landed after the sync record
was written (2026-12-23 09:30 IST, file mtime).

## Local tree identity: stage = mission021 = manifest

- `diff -r mission021 mission021_stage/recovery/mission021`:
  **identical** (no differences), 2026-12-23.
- `sha256sum -c mission021/MANIFEST.sha256` from `recovery/`:
  **16/16 OK**, exit 0. The 17 synced paths are those 16 files plus
  `MANIFEST.sha256` itself.
- Therefore the tree rerun in `REGRESSION_MAP.md` (63/63 PASS) is
  byte-identical to the staged tree the two heads above were synced
  from, as far as the local record establishes.

## Head chain behind Mission 021 (local sync records)

Each row is one `*_stage.muse-github-snapshot-sync.json` in
`recovery/`, read 2026-12-23; both repos carry the same path count
per mission. This is a sequence of sync records, **not** a verified
parent graph (sync records carry no parents field).

| Mission | smart-meter-soc `main` | ai-analog-engineer-research `main` | Paths |
|---|---|---|---:|
| 013 | `51e4c7dcf03eb2e96c36d91fcdff34ac6358fee5` | `87d500f51d6a824f447ca14fccc5be38a52bb44e` | 209 |
| 014 | `dbf1ea485343367a842aad7a8a11ffb7e46c338e` | `5f117055ac5e4412914f6dc4de194db04109d847` | 91 |
| 015 | `e832af73ff13f6c720a59a684d07a7c45cb8cd92` | `10e6acd01559c3a9575d51853951e0efd964b64a` | 111 |
| 016 | `4206b06513c4f5bcbd8508270e19bbee691f6f74` | `d88ad1a324d8db236525af52890080a57b0b191d` | 124 |
| autonomy013 | `c1fc030ee5215c3fabcb78fa2ca708bcc2e4669d` | `00ab0cd85fe9f76192030680659d8fc1b536f67d` | 71 |
| autonomy014 | `5acd17f60789f5f47d08b6479f1724439df50489` | `9b44be7e864c69113b79910084d91e495da70387` | 100 |
| autonomy015 | `3ddf030041827634f3f84765e19a072b9b84fe53` | `cde63cb85ce30a53d8f3af343f1687c3350bd74b` | 86 |
| autonomy016 | `a491aa86477a404017edf63eaba5979f7a2279cd` | `229eda640b839417e135796ff27f6857aaeff717` | 85 |
| 017 | `e8570ff4733af2f2d53df4048dda7382270a3c82` | `c248abe5532979da9aeabd2efbd90b1f9a2d4973` | 24 |
| 019 | `bcaa999f9c1dfa90a317f647756544bb21010f6c` | `719b4960bc522301083fb526fbc09b62b1518890` | 33 |
| 020 | `3cdd905edd597d01abef4c3702d30c9a5d644fed` | `657dc5b8ad5c17c84b5e4d7cb77d79fa84c1b1b0` | 20 |
| **021** | **`dcf8a56b652736a2ebeb14818d498ca465eec48d`** | **`5491993c7b738b5afac5c7d777a8163e743fc4c5`** | **17** |

Cross-checks that hold:

- Mission 021's checkpoint states its verified baselines as smart
  `3cdd905edd597d01abef4c3702d30c9a5d644fed` and AEIC
  `657dc5b8ad5c17c84b5e4d7cb77d79fa84c1b1b0` — exactly the Mission 020
  sync-record heads above.
- Mission 021's `docs/VERDICTS.md` records those 020 heads as
  confirmed via the GitHub connector at that time, preceded in
  history by the Mission 019 heads above. That connector check is
  021's evidence, not re-run here.

Gaps in the local record, noted not filled:

- **No `mission018_stage` sync JSON exists in `recovery/`** (checked
  2026-12-23), so Mission 018 has no row above; its head is not
  established by this workstream. (Earlier missions 003–012 and
  SM-RECOVERY-008/010/011 likewise have stage dirs without a sync
  JSON in `recovery/`; only SM-RECOVERY-009 has one: smart
  `4ec5827a1dd9ef9a56b9ddea3dd26eb7020a4471`, AEIC
  `ae88d6a05f82ea97e5ead63498a4d3d650f796d8`, 83 paths.)
- Sync records prove what was synced from the local stage dir; they
  do not by themselves prove current remote `main`, commit parentage,
  or that no other paths changed in the same commits outside the
  listed 17.

## What this provenance does not change

Mission 021 remains CONDITIONAL_PASS, NOT SYSTEM_READY, production
HOLD; blockers 12 open / 0 retired; capability 3 VERIFIED / 9 PARTIAL;
four baselines HOLD; actual GF180 launches 0; the 12-launch proposal
remains pending, separate, unauthorized, no carryover. Provenance
verification qualifies no circuit and authorizes no launch, push, or
owner-request send.
