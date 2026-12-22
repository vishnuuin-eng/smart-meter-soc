# Authorization request OP-1 (separate; not approved)

## Objective
Extract per-device operating point (Id/Vgs/Vds, all 19 nominal devices,
tt/27C/3.3V) to complete the private foundry flicker-model query pack before
any send. Root cause addressed: whether fnoicor=1 multiplier (f1/f0 ~3.37)
applies at our geometry/bias; grid closure needs k <= 1.320 (min k_max
1.319582 ss/125C), not 1.52. OP-1 itself answers nothing; it prevents a
bounce-back for missing OP data.

## Budget
Cap exactly 1 ngspice invocation. OP-2 variant cap2 adds ss/125C/3.3V.
Send = 0 decks, separate S1 decision, 10 OWNER_FILL fields + signature;
any remainder = do not send. Private draft excluded from any push.

## Dependencies
Owner OWNER_FILL + S1 private/NDA channel decision for send (not for OP
extraction). Tolerance settings declared in deck manifest (diagnostic fence).

## Acceptance
All 19 devices reported with corner/temp/VDD/tolerance declared; values
traceable to deck hash. Missing device/field = FAIL, no partial pack claim.
Reply disposition pre-registered: k <= k_max on every required condition =
eligibility only, owner disposition separate; uncovered corner = ABSTAIN;
k > k_max = not eligible, fallback ladder separate approval. Policy-A
interim (fnoicor=0, SNDR ~87.8 dB) unchanged; f1 ~78.7 dB FAIL visible.

## Impact
Electrical: none (measurement only). PPA: zero change. CPA: 1 verification
evaluation added to ledger; headline CPA remains UNKNOWN.

## Approval wording
"Approve OP-1 cap 1 only (OP before any send). Send remains separate S1
decision at zero OWNER_FILL. No other decks approved."

Phase B147 HOLD; adoption HOLD.
