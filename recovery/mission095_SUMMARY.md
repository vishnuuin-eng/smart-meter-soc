# Mission095 PGA + LDO only
2026-12-26 GF180 3.3V schematic only, no AFE PVT/MC, no layout, no push, production HOLD, ≤105C.
PGA (mission095_pga/REPORT.md): real clockgen+driver Rf16.186k gate ALL_PASS fold0.5198uV asym≤0.399% gain≤0.342% SNDR20 86.69dB; THD tt27 0.050%@20mVpk ss105 0.089%; combined MC n=3/corner no gain/asym fails, ssm40 asym max0.429% thin, offset sd71-197uV retained; real resistors gain -1.001..+0.558% recentre owed after geometry freeze. Failures retired 0 fully qualified (bounded).
LDO (mission095_ldo/REPORT.md): MC vout sigma1.55-1.82mV, PSRRmin worst27.3dB pass provisional20, noise46.4-64.7uVrms 10Hz-100kHz ideal-vref; current-limit candidate short9.86-19.27mA startup peak50.8-55.8mA@10us, PSRR≥28.96 PM≥57 Iq551-552uA; retained divider matching, peaking tail4.11dB/PM43.1, Cpre fast-ramp inrush, prebias backfeed. Failures retired 3 schematic-level (MC/noise/short-inrush evidence).
Next only after owner direction: full AFE PVT/MC, then layout. AFE NOT closed.
