# Mission 087 — Break the loop: decisive test, falsification, two proofs
2026-12-25. No push, production frozen/HOLD, REQUIRE_MANIFEST off.
Analog failures retired: 0 — but loop broken by falsification (below), not another variant.
Firmware RTL slot-load: PASS (first real partitioned ELF execution in RTL).
Routing A75: DRT iter0 completed first time, -36.8% violations, convergence NOT claimed.

## Analog decisive (inW2 + switch W 0.5/0.75/1.0/1.5 only, pre-registered gate)
Gate: fold resid <=0.55uV, asym <=0.5%, |gain err|<=2%, system SNDR20>=85dB.
| swi | PSD@fc ss105 | fold | asym max | gain max | SNDR20 RSS |
|---|---|---|---|---|---|
|0.5|42.5nV/rtHz|0.917uV|1.42%|1.32%|83.01 FAIL|
|0.75|36.7|0.791|0.97%|1.67%|84.07 FAIL|
|1.0|33.3|0.716|1.26%|1.92%|84.74 FAIL|
|1.5|29.1|0.624|1.72%|2.34%|85.62 PASS noise only|
No width passes all gates. Dummy TG falsified. Tran-noise device NOT_RUN
(ngspice-42 TRNOISE source-only, probe-verified); PSD folding validated 1.03x synthetic.
Falsification: PSD^2=floor^2+K/W floor19.6nV/rtHz K=714; switch excess 56% PSD^2 at
swi1.5, Ron dominant 26.4->9.25kohm. Fold gate needs W>=2.65um but asym/gain
extrapolate ~2.5%/-3.5% — widening alone falsified, Ron must decouple from charge.
Next single experiment: swi1.5 x {L0.3, boosted/bootstrapped gate +0.9V Ron/2-3}
vs same gate; OTA floor 19.6->14 cuts W-required to 1.56um.
201mV: 94.11dB RSS PASS unchanged.

## Firmware RTL slot-load PASS
Real M086 resident 4456B +15 slots, soc_full8+boot_verify+exec guard, SPI NOR model.
Boot WFI 201.6ms@10MHz, overlays 9/5/6/4/3/9, IRQ-during-load ISR correct
(M086 fallthrough falsified in candidate; production fw/main.c still has defect),
UART SNRM/AARQ slot loads PASS, corrupt MAC/ABI/resident A/B guards PASS.
Flag: assoc accepted no-auth despite SEC_STAT=2 — owner policy question.
Unverified: GET/PROFILE/CRYPTO slots, provisioned sec, metrology samples, macro timing, OTP.

## Routing A75 DRT
Iter0 completed 6694 vs baseline 10588 (-36.8%), M2 share 87.1->76.8%.
Iter1 partial 4244@60-70% cap-killed, still above baseline iter1 final 3456.
Convergence unproven; ~75-90min uncontended window for iter0-2 (estimate).

## Verdict
Loop broken in method: one gate, one sweep, architecture falsified with quantified
next lever (decouple Ron/charge), plus firmware proof and routing trajectory proof.
Production HOLD, failures retired 0, no tapeout claim.
Evidence: mission087_analog/ mission087_firmware/ mission087_routing/ SUMMARY.md each.
