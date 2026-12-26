# Mission 091 — AFE closure with uploaded papers
2026-12-26. Schematic only, layout gated, no push, production HOLD, ≤105C. POR42 NOT executed.
Papers identified: Chen et al ISCIT2005 low-kickback comparator; Kim&Jang ACCESS2025 95.8dB IADC DOI10.1109/ACCESS.2025.3583830; Pertijs&Kindt JSSC2010 ping-pong AZ+chop CFIA; Drung&Storm TIM2011 ultralow-noise chopper low charge injection; Pandey POR DOI10.1049/el.2014.4203; sub-1V BG DOI10.1049/el.2014.4521 (not adopted, 3.3V design). PDFs not republished.
Failures retired: 1 schematic-level (PGA driver-integrated). AFE NOT closed / NOT_QUALIFIED overall.

## PGA/bootstrap — mission091_pga/REPORT.md
Clock sequencing only fix (Pertijs settling phase/Drung guard analogue): cmd+8ns, div=cmd+25ns, B guard+10ns. Integrated ALL_PASS gain -0.24..+0.90%, asym<=0.380%, ripple47-50mVpp, fold0.519uV, SNDR20 86.70dB[E], THD0.124-0.126%, MC bounded pass. Oxide driver<=4.74V TG<=3.45V, startup margins thin. Skew budget ~6ns, real clock-gen owed.

## BG/POR — mission091_bg_por/REPORT.md
ff-40 slow-ramp stuck FIXED in-deck 16/16 starts vref1.2127V (Pandey masked supply-prop seeds, detector redesign). Const recentre -9.3mV, trim MC 18/18 max0.439mV box<=3.16ppm/K. Pandey POR hysteresis25-30mV, gated nb<=0.096mV. Retained: raw nb +366..410mV FAIL<=50, brownout transistor comparator owed, chopped ripple max3.20mVpp no offset benefit, larger/global MC owed.

## Comparator/LDO — mission091_comp_ldo/REPORT.md
Chen separate-preamp principle + dual-pair CMFB: CM1.648-1.652V, R+-20% 1.645-1.659V, kick CM<=0.171mV diff<=0.113mV, offset sigma0.58-0.62mV bounded. LDO gb_cc2_cfb2 PM improved 37-52deg light load (ss105 0.05mA >=45 unproven), PSRRmin>=28.4dB, Iq451uA; bleeder variant PM>=51 Iq650uA owner decision. 2 external caps BOM owner decision.

## Next one-by-one
Real clock-gen skew, BG raw-nb+brownout+global MC, comparator vrefcm/area, LDO BOM/Iq decision, then full AFE PVT/MC. Layout only after schematic pass.
