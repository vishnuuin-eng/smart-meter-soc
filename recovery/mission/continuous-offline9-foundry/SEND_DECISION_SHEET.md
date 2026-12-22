# Foundry query — recipient / send decision sheet (OWNER FILLS + SIGNS)

**Status: NOT SENT. Nothing in offline9 authorises sending.** Policy A interim;
adoption/freeze HOLD; fnoicor=1 (~78.7 dB) + 20 mV FAIL retained.
No recipient name/address is recorded in the mission files — none is invented
here. Owner supplies every `[OWNER: …]` field.

## Decision required (tick exactly one, then sign)
- [ ] **S1 Private foundry/aggregator channel (recommended first):** send
  corrected pack (§REPORT fixes F1–F6) under existing NDA / customer support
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
  partner) who holds the foundry relationship: `[OWNER: intermediary]`.

## Fields owner must supply before any send
| field | value |
|---|---|
| Recipient org + named contact / ticket route | `[OWNER: ]` |
| Sender identity (person, org, role) shown to recipient | `[OWNER: ]` |
| Customer/NDA status (open-PDK only vs GF customer vs via aggregator) | `[OWNER: ]` |
| Confidentiality marking + NDA reference (if S1/S5) | `[OWNER: ]` |
| Reply deadline D1 + escalation contact | `[OWNER: date]` |
| Volume/timeline context disclosed? (none / range / exact) | `[OWNER: ]` |
| Attachments approved (extracted C1–C3 tables only — NOT REPORT.md) | `[OWNER: list]` |
| Who sends (owner personally vs authorised agent) + channel | `[OWNER: ]` |
| Reply handling: where filed, who may see it, decision meeting date | `[OWNER: ]` |

## Channel comparison [P rubric, no vendor facts asserted]
| criterion | S1 private | S2 public | S5 intermediary |
|---|---|---|---|
| Authority on percentile/yield (Q1/Q5/Q8) | highest | low–medium | medium (relayed) |
| IP disclosure | amber pack, NDA-bounded | green stripped only | amber, two-party |
| Response likelihood / speed | `[U]` depends on customer status | `[U]` community-dependent | `[U]` relationship-dependent |
| Cost | possible support/NDA overhead `[U]` | ~zero direct | fee `[U]` |
| Creates production-PDK route (Q7) | yes, if eligible | no | possibly |

## Pre-send checklist (all must be YES)
- [ ] F1–F6 corrections applied (stale shares/ratio, bias points, PDK rev,
  provisional-amplitude disclaimer, intermediate-k branch, attachment extract)
- [ ] Redaction scan re-run on final text: 0 forbidden hits; amber list
  consciously approved for the chosen channel
- [ ] No internal file attached (no REPORT.md / results.json / ledger / decks)
- [ ] Deadline + fallback trigger dates entered in REPORT §4 ladder
- [ ] Owner signature + date: `[OWNER: ]`
