# Cross-repo contract v2
Executable: contract_v2.py (validate_envelope/make_envelope/sanitize). Supersedes adapter v1.0
transport rules for physical/system evidence; v1 envelopes now ABSTAIN (version mismatch, no best-effort parse).
Directions: smart_meter_to_aeic (chip outputs -> agent research) / aeic_to_smart_meter (agent code/results -> chip).
Chip outputs belong in smart-meter-soc, agent code in ai-analog-engineer-research; contract transports
evidence only and grants NO approval. v2 requires provenance{source_mission,evidence_level,label},
reserved_gates canonical echo (incl. klayout_install, spec_relaxation), geometry status enum with
Magic-PASS != foundry_signoff guard, numeric CPA only with prospective_accounting, blocker retirement
only with closure_evidence. Sanitization as v1: secret-named keys dropped, emails/abs paths redacted,
NaN/inf -> null + named. Unknown fields -> reject.
