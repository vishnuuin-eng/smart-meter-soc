# Acceptance A-P
A Auth CONDITIONAL_PASS (38/38; legacy originals unpatched)
B Provenance CONDITIONAL_PASS (snapshot sync gaps recorded)
C Architecture VERIFIED_PASS (cascode mandatory, simple infeasible)
D Sizing VERIFIED_PASS tt/PVT-sibling, MC n=12 conditional
E Layout VERIFIED_PASS Magic scope
F Connectivity VERIFIED_PASS LVS+mutations5/5
G DRC CONDITIONAL_PASS Magic0; KLayout BLOCKED
H LVS VERIFIED_PASS unique
I PEX CONDITIONAL_PASS cap-only; R BLOCKED env, analytic bound
J Postlayout VERIFIED_PASS tt err+0.196% Rout1081k
K PVT/mismatch CONDITIONAL_PASS sibling PVT, MC small
L Reliability NOT_STARTED (EM/antenna/latchup not run)
M Learning CONDITIONAL_PASS break-even quantified, no net claim yet
N Recovery CONDITIONAL_PASS durable auth store; env loss documented
O Efficiency CONDITIONAL_PASS evals tracked CPA UNKNOWN
P Smartmeter CONDITIONAL_PASS chop root cause, AFE/f1/20mV FAIL retained
Production NOT approved.
