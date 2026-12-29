# Mission136 summary — reduce analog area more (BG+LDO)
No push, production HOLD, AFE not closed, 0 fully qualified.
BG136 PTAT-rot90 symmetry repack: 800,392 -> 713,763 um2
(881.1x810.0, -10.8%), DRC geometry0 (48 density), LVS match,
no device/value change. LDO136 ppolyf_u_3k divider/attenuator/
mega (Rz/Rgc/Rsense/Rg kept ppolyf_u): 249,355 -> 121,657 um2
(322.1x377.7, -51.2%), DRC geometry0 (16 density), LVS match,
ngspice PSRRmin/vout/Iq ~unchanged tt27/ss105/ff-40 (anchor
exact). Drawn analog 1,716,773 -> 1,502,446 um2 (-12.5%) [M sum].
Envelope refit [E] columns channels|BG136|east stack:
2296.1x810.0=1.860mm2 fill80.8% vs 1.999mm2/85.9% M134;
placement arithmetic only, assembly routing/pin/PEX owed,
B135 BG-right refit also owed. Retained: LDO 3k TC -1670ppm/K
ratio-cancel/absolute-current shift, matching MC (no Pelgrom
term), startup/brownout/noise/PEX requal; BG PEX/MC/noise,
density fill, EM/IR. Reports: mission136_bg_shrink/REPORT.md,
mission136_ldo_shrink/REPORT.md. Staged local 121-136 unpushed.
