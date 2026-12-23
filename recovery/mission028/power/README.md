# Mission028 power sensitivity (offline, 0 sims, no push/zip)

Base: `mission027/power_bias/power027*`. Checker: `python3 power028.py`
(stdlib) writes `power028_summary.json`, `power028_output.txt`.
Screen preserved: code0-vs-prior raw deck delta ≤60 µW at 3.6 V, **fixture
included, no retrospective subtraction**. Components [M027/P]: bank
7.936 µA = 28.5696 µW (31×256 nA, code-independent), shared ref 4.096 µA =
14.7456 µW, ideal fixture 4.096 µA = 14.7456 µW (ineligible, not product).

| Case | Total µW | Margin vs 60 µW | Verdict |
|---|---:|---:|---|
| Nominal (bank+ref+fixture) | 58.0608 | **+1.9392** | PASS screen |
| Bank +5% only | 59.48928 | **+0.51072** | PASS screen |
| Bank+ref +5%, fixture fixed | 60.22656 | **−0.22656** | FAIL screen |
| All +5% (bank+ref+fixture) | 60.96384 | **−0.96384** | FAIL screen |

Breakeven rises consuming the 1.9392 µW nominal margin exactly:
**bank+ref with fixture fixed +4.477%**; all currents +3.340%; bank only
+6.788%. So the screen survives a +5% bank-only deviation (lambda [E/U]) with
0.51072 µW left, but a +5% rise in bank+ref together already breaches it —
the margin is thin against process/temp/lambda/operating-point shift, all
unmeasured (0 sims). Breach under the preserved screen = FAIL/stop; no
post-hoc re-thresholding, and excl-fixture 43.3152 µW may not be substituted
after seeing the raw total.

Retained from mission027: fixture is not product — product accounting must
add a real nb_trim_i generator ([E/U] 25.98–27.24 µW shared) instead of the
14.7456 µW fixture, not assume it free; decoder/register power absent from
deck [U]; +14−0 is a separate ≤10 µW screen (sink 224 nA = 0.8064 µW) that
cancels bank/ref/fixture and validates none of them; extractor
idd = −mean(i(vdd)), window 4T<t<11T, frozen. Nothing qualified.
