# Foundry query — recipient / send decision sheet (OWNER FILLS + SIGNS)

**Status: NOT SENT. Nothing in offline9/offline10 authorises sending.** Policy A interim;
adoption/freeze HOLD; fnoicor=1 (~78.7 dB) + 20 mV FAIL retained.
No recipient name/address is recorded in the mission files — none is invented
here. Owner supplies every `OWNER_FILL` field.

## Decision required (tick exactly one, then sign)
- [ ] **S1 Private foundry/aggregator channel (recommended first):** send
  corrected pack (offline10 corrected pack, fixes F1–F6 applied; OWNER_FILL fields remain) under existing NDA / customer support
  route. Only channel that can authoritatively answer Q1 percentile, Q5
  design policy, Q6 PCM/test data, Q8 breakeven bound.
- [ ] **S2 Public open-PDK channel:** send ONLY the stripped variant (Q1–Q4,
  Q7 generic semantics; no geometries, currents, shares, spec, breakeven,
  product). Cheaper/faster, but answers may be non-authoritative for
  production silicon and disclosure is permanent/public.
- [ ] **S3 Staged S2→S1:** generic public semantics first; private pack only
  if public answer is absent/ambiguous by deadline D1 below.
- [ ] **S4 Do not send:** accept fallback ladder (REPORT §4); f1 FAIL and
  adoption HOLD remain until test-structure or spec/architecture decision.
- [ ] **S5 Send via intermediary** (design service / MPW aggregator / academic
  partner) who holds the foundry relationship: `OWNER_FILL`.

## Fields owner must supply before any send
| field | value |
|---|---|
| Recipient org + named contact / ticket route | `OWNER_FILL` |
| Sender identity (person, org, role) shown to recipient | `OWNER_FILL` |
| Customer/NDA status (open-PDK only vs GF customer vs via aggregator) | `OWNER_FILL` |
| Confidentiality marking + NDA reference (if S1/S5) | `OWNER_FILL` |
| Reply deadline D1 + escalation contact | `OWNER_FILL` |
| Volume/timeline context disclosed? (none / range / exact) | `OWNER_FILL` |
| Attachments approved (FOUNDRY_QUERY_PACK_CORRECTED.md + ANNEX_C1_C2_C4.md only — NOT any internal REPORT.md/results/ledger/deck) | `OWNER_FILL` |
| Who sends (owner personally vs authorised agent) + channel | `OWNER_FILL` |
| Reply handling: where filed, who may see it, decision meeting date | `OWNER_FILL` |

## Channel comparison [P rubric, no vendor facts asserted]
| criterion | S1 private | S2 public | S5 intermediary |
|---|---|---|---|
| Authority on percentile/yield (Q1/Q5/Q8) | highest | low–medium | medium (relayed) |
| IP disclosure | amber pack, NDA-bounded | green stripped only | amber, two-party |
| Response likelihood / speed | `[U]` depends on customer status | `[U]` community-dependent | `[U]` relationship-dependent |
| Cost | possible support/NDA overhead `[U]` | ~zero direct | fee `[U]` |
| Creates production-PDK route (Q7) | yes, if eligible | no | possibly |

## Pre-send checklist (all must be YES)
- [x] F1–F6 corrections applied locally in continuous-offline10-foundry/
  (checker-verified; per-device Vgs−Vth/Vds + mirror currents still
  OWNER_FILL — not recorded, need approved OP extraction or owner values)
- [ ] Every OWNER_FILL completed (sender, recipient, NDA, deadline,
  PDK-rev wording, supply range, disposition owner, attachments)
- [ ] Redaction scan re-run on final text: 0 forbidden hits; amber list
  consciously approved for the chosen channel
- [ ] No internal file attached (no REPORT.md / results.json / ledger / decks)
- [ ] Deadline + fallback trigger dates entered (offline9 REPORT §4 ladder)
- [ ] Owner signature + date: `OWNER_FILL`
