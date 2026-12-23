# Prior push mechanism (inspected mission021–023) + Mission 024 procedure

No push performed in part C. This records how previous missions pushed so
the coordinator can repeat it exactly.

## What the evidence shows

- Work tree: `recovery/missionNNN/` (CHECKPOINT.md, MANIFEST.sha256,
  docs/, code). MANIFEST.sha256 lists every other file with paths relative
  to `recovery/` (e.g. `mission023/docs/ISOLATION_PLAN.md`); the manifest
  itself is synced but not self-listed (023: 7 listed + manifest = 8 paths).
- Stage tree: `recovery/missionNNN_stage/recovery/missionNNN/…` — a copy
  nested so repository-relative paths are `recovery/missionNNN/…`.
  Verified 2026-12-23: `diff -r mission023 mission023_stage/recovery/mission023`
  identical. Stage = work tree byte-for-byte, nothing extra.
- Sync record: `recovery/missionNNN_stage.muse-github-snapshot-sync.json`,
  adjacent to (not inside) the stage dir, never pushed. Ordered JSON array,
  one entry per repo push:
  {owner, repo, branch, source_dir (absolute stage path), commit_sha, paths[]}.
  Mission023 entries: smart-meter-soc `4c279e85d123c2f02f25b0fa8a830d9062bdafa3`,
  ai-analog-engineer-research `bb26804fc3e91f42f90d5edf3dc89f2c1982194b`,
  owner vishnuuin-eng, branch main, identical 8 paths in both repos.
  Same pattern 021 (17 paths) and 022 (17 paths): identical path set pushed
  to both repos from the same stage dir; only repo/commit_sha differ.
  Baseline chain: each mission's CHECKPOINT cites the previous mission's
  sync-record SHAs (023 baseline smart 47b22e99… = 022 smart head).
- Mechanism is the GitHub connector snapshot push, not local git:
  `/opt/hatch/bin/github push-files` (MCP push_files) per
  /opt/hatch/connectors/github/references/snapshot-push.md. Snapshot =
  create/update UTF-8 files only; no deletions, binary, symlinks, modes,
  branches/tags/history. Limits 2,000 files / 16 MiB; whole snapshot
  rejected on any invalid/non-UTF-8/duplicate path. Each write call needs
  fresh approval. Sync records prove what was synced from the stage dir;
  they do not prove current remote main or commit parentage — remote head
  confirmation is a separate connector list_commits check (021 did one;
  022 provenance explicitly did not re-query).

## Mission 024 push procedure (coordinator, after checkpoint freeze)

1. Freeze `recovery/mission024/`; write MANIFEST.sha256 (paths relative
   to recovery/, manifest excluded from itself); verify
   `sha256sum -c mission024/MANIFEST.sha256` from recovery/ all OK.
2. Build stage: copy to `recovery/mission024_stage/recovery/mission024/`;
   `diff -r mission024 mission024_stage/recovery/mission024` must be empty.
   Exclude __pycache__, raw decks/logs, binaries, sync JSONs at any depth.
3. Paths manifest: NUL-delimited file OUTSIDE the stage dir listing exactly
   the repository-relative `recovery/mission024/…` paths (manifest included),
   ≤1 MiB, ending in NUL. No `*.muse-github-snapshot-sync.json[.tmp-*]`.
4. Pre-push checks per repo (smart-meter-soc, then ai-analog-engineer-research):
   `github status`; list_commits on main to record current head (expected
   023 heads above unless a later commit landed — reconcile if changed);
   mission024 paths have no sync base, so get_file_contents must confirm
   remote absence; any existing remote file = divergence, stop and obtain
   explicit overwrite intent. Do not treat head SHA as sync base.
5. Push each repo (separate approval each):
   `github push-files --owner vishnuuin-eng --repo <repo> --branch main
   --message <message> --source-dir <abs mission024_stage> --paths-file <paths>`
   Same source dir and paths file for both repos, as 021–023.
6. On confirmed success + full commit SHA only: append entry
   {owner, repo, branch, source_dir, commit_sha, paths} to
   `mission024_stage.muse-github-snapshot-sync.json` via tmp file +
   atomic rename; retain earlier entries. Failed/uncertain write: record
   unchanged, inspect remote state before any retry (first attempt may
   have succeeded). Never take SHA from a later head lookup.
7. Read back: list_commits confirms new head = recorded SHA per repo;
   spot-check get_file_contents vs stage bytes. Report both SHAs.
8. ZIP deliverable must be same content as stage/push: build from
   mission024/, verify on disk exists/non-empty, `unzip -t` clean, record
   SHA-256 before attaching (AGENTS.md lesson, mission013 ZIP incident).
