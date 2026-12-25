# Missions 060-062 step-by-step closure — CONDITIONAL_PASS, production HOLD
2026-12-25. Owner: implement failed ones step by step, thorough research/analysis.
Prior attempt produced slices 060-062 locally, interrupted before ZIP/push;
this relaunch verified manifests (sha256 clean) and packages them. Gates
provisional engineering gates, <=105C, none relaxed. Detail in each README/CHECKPOINT.

## Step 1 PGA trim + Vcm ripple (060)
- CORRECTION: m059 5.4mV PGA offset was loaded loop-gain collapse of a
  simplified deck (gain 5.5-6.1), not trimmable, not PGA of record.
- Real m044 PGA at CM1.65: offset -1.6..+2.0uV in-ref, gain 7.9997-7.9998
  tt/ss/ff -40/27/105C. Trim DAC LSB 36.6-67.0uV, range >=+-1.13mV.
- Static SAR falsified (creates -992uV chopped); chopped-averaged SAR
  verified 2 MC seeds, resid -2.6/+19.4uV, floor ~half-LSB, digital fine cal owed.
- Vcm ripple 31.9mVpp -> split packet x4 + Kelvin 5k: clean 1.23-1.62mVpp
  all corners; comp-cap/FF pulse falsified. Dirty node 9.4-9.8mVpp retained.

## Step 2 BG slow-ramp/ff TC/ripple (061)
- Pick bg061_donly/chop: diode floor pg>=0.85V + weak stacked clamp +
  TC recentre seed2 345u/r2 574u; chop switches W20->W1.
- Slow-ramp peak 1.80-1.95V FAIL -> worst 1.252V ss-40 (<1.276 provisional),
  all ramps lock, brownout recovery no latch; POR blanking still mandatory.
- Box TC tt13.3/ss22.0/ff20.9 ppm/K PASS <=25 (ff was 29); Vref1.2169 tt25.
- Chopped ripple 73-134uVpp (Cvref47p ext) vs 2.0mVpp; Cv area trade retained.

## Step 3 Passives layout + RC PEX + flicker (062)
- MIM/resistor banks drawn: DRC geometry-clean (density-only), LVS PASS all,
  extracted values exact. Areas sparse not PPA; Cfb47p=23.5k um2 floor cost.
- RC PEX UNBLOCKED: flatten + Magic extresist recipe, validated vs analytic
  (14.70 vs 15.0 ohm). OTA RC post-layout PM 52-53deg PASS, ss105 UGB
  7.84MHz <8 pref FAIL retained (cap-only 8.60 superseded).
- Flicker f1 SNDR 77.6/78.8dB FAIL retained; chop residual r<=0.39-0.45
  closes on paper, tran-noise qualification owed. 20mV FAIL retained.

## Retained / next
PGA dynamic gain/ripple pre-LPF, SAR meas path/RTL + corner MC, Vcm dirty,
BG MC/tran-noise/layout, POR42 (owner), passive compaction/matching,
comp/BG/PGA RC extraction, OTA UGB recovery, chop tran-noise, sensor/
referral freezes. Chip NOT pass, production HOLD.
Excluded from text push: binary GDS/lyrdb/lvsdb + large raw logs, listed
with hashes in MANIFEST_060_062.json, in ZIP where size permits / local.
