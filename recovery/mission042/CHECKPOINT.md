# Mission 042 — CONDITIONAL_PASS, production HOLD (not CLOSED)
I_merge_GH trim MC VERIFIED PASS ff+ss seeds101-111: ff105 screen150.1 ff-40 246.1 ss105 100.0 ss-40 319.7 uV vs500; untrimmed FAIL retained; n=11 not yield.
Post-layout I core: ss105 gain112.2 UGB8.15MHz PM37.4 PASS pref (040:35.1/6.39); tt118.0/10.04/45.4 ff-40 114.2/12.05/47.0 ff105 104.8/9.02/45.8. Cap-only PEX, slew post-layout NOT_RUN.
Physical: I core GDS128.7x134.5=17310um2 core only; F3 14938 incl aux NOT proven, segmented core+aux+CAP deficit +2310um2(+15.5%), CAP overlay unproven. Fill DRC0, core 7 density-only; LVS PASS augmented only, FAIL vs as-simulated (dummies+NCASC bulk). NCASC bulk=vss recommended (-4.9dB ss, rerun D/MC mandatory).
Retained FAIL: 20mV, SC-pin noise79.1dB, ss0.1% settle to2.05V static CM, CMRR-DC ss full58.3, PSRR@fchop56.1, F3 fit, aux layout, RC PEX.
Next: bulk=vss D/MC/noise rerun; CAP-overlay/segmented drawn layout or area restate >=17.3k+aux; dedicated BW-limited PGA; CM/settle owner disposition.
