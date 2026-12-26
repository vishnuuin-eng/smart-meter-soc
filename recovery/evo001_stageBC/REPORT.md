# EVO-001 Stage B/C bounded implementation
Research only, no push, production HOLD, Mission098 untouched.
- Evidence adapter src/evidence_adapter.py: recomputes flags, absolute gates,
  complete corners, hash/topology/provenance binding, fail-closed.
- Negative controls: 16/16 tests pass incl. impossible-negative+false-flags
  (audit sec D), relative-win-absolute-fail, NaN/Inf/bool, wrong unit,
  missing corner/gate, stale/partial manifest, timeout/crash, topology.
- Playbook PLAYBOOK.md (methodology reimplemented, no upstream code copied;
  upstream MIT notice would be required if code ever vendored - Stage B full
  checkout/license inventory NOT_RUN, needs offline acquisition authorization).
- CPA transfer: synthetic A/B evals 114->76 (-33.3%), valid 4/5 both,
  false accepts 0, CPA unknown (human/licence unknown). Exploratory only.
- AFE application (reported 093-097): PGA096/LDO097/BG093 all correctly
  NOT_QUALIFIED (layout/PEX manifest missing; LDO brownout -34.9mA gate fail;
  BG trim MC missing). No silent promotion - adapter works as intended.
Verdict: CONDITIONAL_PASS research; NOT_QUALIFIED production. Next: owner
authorize Stage B checkout + real-cost CPA pilot on one circuit family.
