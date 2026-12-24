# Mission034 OTA post-layout milestone — iterative layout/schematic agents
Owner full control, temp <=105C, OTA only, production HOLD. CONDITIONAL_PASS (not milestone closed).
## A Combined Cl3p+trim MC PASS; real bias iterated
Cl3p+per-die trim ff105 screen315.6 max298 PASS, ff-40 screen219.2 PASS (ideal fixture).
gen028 real bias FAIL all axes (current +30.8/-23.4%, startup oscillates, integrated D 1151/2351 FAIL).
gen034c iteration PASS nominal/startup: I 4.059-4.108uA trimmed, startup 7-12us, integrated D within 6uV Phase A. MC with gen034c not yet run; Rset trim mandatory.
## B Layout interconnect + density + LVS + PEX
All 6 arrays interconnected 340x142.7um. DRC geometry PASS, density 10 die-level; dummy-fill variant full deck SUCCESS 0 violations.
LVS PASS vs augmented as-laid netlist 17/17; vs clean029 as-is FAIL 2 classes: 12 dummy fingers, NCASC bulk nd vs vss (DNWELL or schematic change decision).
PEX Magic 1145fF total, ND1C/2C 56fF each, NA122 NB110 NT102 OUT82 fF. No RC/post-layout sim yet.
## C Flicker sampled + parasitic budget
033 chopped estimate superseded: sampled instant chop 3.09uV ss105 (alias x5.9), SNDR est 93.3dB@201mV OTA-ref, 73.2@20mV. Referral x4 warning, closure NOT proven, kT/C separate.
Parasitic: nd2c PM killer, budget nd2c <=~100fF; PEX 56fF within budget. D insensitive <=300fF.
## Learning
R-alias: sampled noise instant-like, aperture model ruled out; chop alias penalty must budget.
R-bulk: layout bulk reality vs schematic nd bulk mismatch caught only by LVS as-is.
R-biasgen: servo stability + Rset TC/corner dominate trim bias; per-die Rset trim mandatory.
R-fill: datatype dummy fill closes density at block level.
## Next gates to milestone
gen034c MC ff/ss, NCASC bulk decision+resim, chop-switch layout, RC PEX + post-layout sim, flicker referral freeze + sampled evidence, Rset trim implementation.
