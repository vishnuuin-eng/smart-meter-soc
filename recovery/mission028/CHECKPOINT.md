# Mission 028 — Repair trim bias, wider Int1 layout (offline)
Verdict CONDITIONAL_PASS offline. NOT SYSTEM_READY, production HOLD, 12 blockers open/0 retired, capability 3 VERIFIED/9 PARTIAL. 0 simulations. Gate0 pending, Gate1/2+12-launch HOLD. Heads smart 23f99e40c2460640ef6e670aeedb3405b673744f AEIC adc7f71cb781a879422c34c610d2a661acec61db.
## Lead
Bias: 027 generator KCL-impossible at nt (PMOS pair + NMOS tail all draw from nt), 4/4 false passes reproduced; corrected trim_bias_gen028 high-side PMOS tail, two-stage servo, seed deleted, checker 18/18 mutations rejected, valid PASS. Generator 8.448uA/30.4128uW shared, x3 product 130.8672uW, footprint ~12,597um2 [E/U], 4.096uA+-10%/<=5% temp UNVERIFIED, Rset corner needs trim.
Layout fixed frame: 25 boxes 253,215um2 contained, 0 overlaps/overlay intersections, Int1 181x87=15,747 vs 15,668.25 spare78.75, nd 6/6um matched [P]. Full demand 451,286.28: usable margin -30,536.28, gross90 reserve -42,911.28 (minH304), usable90 -72,611.28 (minH324) FAIL both, no fit. DRC/LVS/PEX NOT_RUN.
Power diagnostic: nominal58.0608 margin+1.9392; bank+5 59.48928/+0.51072; bank+ref+5 fixture fixed60.22656/-0.22656 FAIL; breakeven4.477%.
Retained hot MC714.79/572.86 FAIL, flicker,20mV,fit,foundry,POR,security. Next: owner reserve definition + Gate0 proof only or HOLD.
