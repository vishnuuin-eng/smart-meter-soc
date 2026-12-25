# Smart Meter SoC on GF180MCU — README (STAGED DRAFT, Mission063 Batch1, 2026-12-25)

> No top-level README existed in meter/ (verified 2026-12-25). This is a
> new staged draft in mission063_batch1/docs/; originals untouched,
> nothing pushed. Parent/owner decide final location.

India smart-meter SoC (IS 16444 / IS 15959 DLMS-COSEM target, BIS type
testing later), GF180MCU, die 3.3x3.3 mm, RV32IMC + metrology +
3-channel sigma-delta AFE, 16 KB imem + external SPI flash overlay
(no embedded flash, owner decision 2026-12-24), dedicated chopped
PGAx8, CM <= 1.70 V, gates at <= 105 C. PPA is top priority.
Production HOLD; chip NOT pass; Missions 060-062 CONDITIONAL_PASS
(see recovery/CHECKPOINT_060_062.md in stage / mission READMEs).

Repos (REPORTED heads 2026-12-25, see REPO_AUDIT_063.md):
smart-meter-soc `fa6c946`, ai-analog-engineer-research `d94062d`.
Chip outputs -> smart-meter-soc; agent code -> AEIC research repo.
Raw EDA artefacts stay local under SHA-256 manifests (.gitignore).

Start: `source recovery/env_init.sh && bash recovery/env_check.sh`.
Retained FAILs: flicker fnoicor=1, 20 mV SNDR, routing convergence,
POR42 (owner), sensor/referral freezes. See gate register draft.
