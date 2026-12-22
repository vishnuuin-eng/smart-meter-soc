# OP-1 cap1 — PASS extraction; foundry send NOT authorized

Owner-approved OP-1 cap1 only. Spent **1/1**, rc=0, ngspice-42, typical/27C/3.3V,
fnoicor=0, default tolerances declared (reltol 1e-3, abstol 1e-12, vntol 1e-6).
Deck circuit-identical to Policy-C c1_typical_t27_f0 (noise replaced by op+show all),
sha256 `e626e80faa752420651dd2288e1458fea9dfcc53e91d345754e8d0fcb27a6a1c`. All **19/19 devices** reported Id/Vgs/Vds (+Vth/Vdsat/gm/gds).
pfet Vgs/Vds/Vth are ngspice magnitudes (actual negative).

| device | model | W/L um | m | Id uA | |Vgs| | |Vds| | |Vth| | Vdsat | gm mS | sat margin |
|---|---|---|---|---|---|---|---|---|---|---|
| m.xbg.xmbncs.m0 | nfet_03v3.14 | 10/4 | 12 | 5.9842 | 0.6446 | 0.6446 | 0.6577 | 0.0637 | 0.1126 | 0.5809 |
| m.xbg.xmbnr.m0 | nfet_03v3.14 | 11/7.9 | 2 | 12.0000 | 0.8977 | 0.8977 | 0.6519 | 0.2081 | 0.0858 | 0.6897 |
| m.xbg.xmbnref.m0 | nfet_03v3.14 | 11/7.9 | 2 | 5.9842 | 0.8136 | 0.8136 | 0.6519 | 0.1522 | 0.0572 | 0.6615 |
| m.xbg.xmbpcs.m0 | pfet_03v3.14 | 10/4 | 12 | 12.0426 | 0.9216 | 0.9216 | 0.7705 | 0.1351 | 0.1261 | 0.7865 |
| m.xbg.xmbpr.m0 | pfet_03v3.14 | 10/2 | 1 | 12.0000 | 1.1777 | 1.1777 | 0.7751 | 0.3114 | 0.0552 | 0.8664 |
| m.xbg.xmbpref.m0 | pfet_03v3.14 | 10/2 | 3 | 12.0426 | 0.9955 | 0.9955 | 0.7751 | 0.1858 | 0.0956 | 0.8097 |
| m.xbg.xsrcn.m0 | pfet_03v3.10 | 5/2 | 1 | 5.9842 | 1.1777 | 1.8418 | 0.7750 | 0.3112 | 0.0275 | 1.5306 |
| m.xbg.xsrcp.m0 | nfet_03v3.14 | 11/7.9 | 2 | 12.0426 | 0.8977 | 1.3830 | 0.6519 | 0.2081 | 0.0860 | 1.1749 |
| m.xota.xmnc1.m0 | nfet_03v3.14 | 10/4 | 4 | 12.1952 | 0.7634 | 0.6853 | 0.6577 | 0.1220 | 0.1453 | 0.5634 |
| m.xota.xmnc2.m0 | nfet_03v3.14 | 10/4 | 4 | 12.1952 | 0.7630 | 0.9548 | 0.6577 | 0.1217 | 0.1453 | 0.8331 |
| m.xota.xmnf1.m0 | nfet_03v3.14 | 10/7.9 | 11 | 59.8899 | 0.8977 | 0.6948 | 0.6519 | 0.2081 | 0.4282 | 0.4868 |
| m.xota.xmnf2.m0 | nfet_03v3.14 | 10/7.9 | 11 | 59.8901 | 0.8977 | 0.6952 | 0.6519 | 0.2081 | 0.4282 | 0.4871 |
| m.xota.xmp1.m0 | pfet_03v3.14 | 10/1.8 | 13 | 47.6947 | 0.9704 | 1.9256 | 0.7761 | 0.1697 | 0.4174 | 1.7559 |
| m.xota.xmp2.m0 | pfet_03v3.14 | 10/1.8 | 13 | 47.6949 | 0.9704 | 1.9252 | 0.7761 | 0.1697 | 0.4174 | 1.7555 |
| m.xota.xmpc1.m0 | pfet_03v3.14 | 10/4 | 12 | 12.1952 | 0.9228 | 0.9228 | 0.7705 | 0.1358 | 0.1270 | 0.7870 |
| m.xota.xmpc2.m0 | pfet_03v3.14 | 10/4 | 12 | 12.1952 | 0.9230 | 0.6531 | 0.7705 | 0.1359 | 0.1269 | 0.5172 |
| m.xota.xmpout.m0 | pfet_03v3.14 | 10/2 | 3 | 12.1952 | 0.9971 | 0.9969 | 0.7751 | 0.1869 | 0.0962 | 0.8100 |
| m.xota.xmpref.m0 | pfet_03v3.14 | 10/2 | 3 | 12.1952 | 0.9971 | 0.9971 | 0.7751 | 0.1869 | 0.0962 | 0.8102 |
| m.xota.xmtail.m0 | pfet_03v3.14 | 10/2 | 8 | 95.3896 | 1.1777 | 0.6796 | 0.7751 | 0.3114 | 0.4385 | 0.3682 |

Checks: tail 95.390 uA = mp1+mp2; fold1 59.890 = mp1+mnc1; all sat margins >0,
min 0.368 V; i(vdd) -149.81 uA; out=inp=1.65 V.
Flag: xbg.xmbncs |Vgs| 0.6446 < |Vth| 0.6577 (near/sub-threshold bias diode).

Acceptance met: 19/19 devices, corner/temp/VDD/tolerance declared, deck-hash traceable.
OP-1 answers nothing alone; foundry pack send remains separate S1 + OWNER_FILL decision,
**not sent**. k<=1.320 grid closure / f1 ~78.7 dB FAIL / Policy-A interim unchanged.
Phase B147 HOLD, adoption HOLD, PPA unchanged (die 3.3x3.3, logic 1.037, SRAM 3.109 mm2,
AFE 4.77 mW, FW 14,718 B), CPA headline UNKNOWN (+1 verification eval).
