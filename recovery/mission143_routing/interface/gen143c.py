#!/usr/bin/env python3
"""Mission143C pads/interface top-level routing audit+plan.
DEF-level escape/trunk plan with die coordinates (um, origin SW die corner).
Sources: pad_plan.json (89 pads), Mission138 DEF pad coords, Mission137
B137 placements (core offset 380,380), block .subckt port lists
(PGA124/INT1_128/INT2_128/COMP128/LDO140/BG140_X2/POR132/BIAS132/CLK132),
Mission108/140 LDO decks (Rpre5 Cpre100n Cout150n ESR0.05, il5m).
This is a plan/audit, NOT routed GDS, no DRC/LVS/PEX claim.
"""
import csv, json, os
HERE=os.path.dirname(os.path.abspath(__file__))
# ---- B137 placements core-local -> die ----
PL=[("PGA_V",15.6,0,297.5,340.5),("INT1_V",63.8,348.5,201.1,169.8),("INT2_V",0,526.3,145.1,180.9),("COMP_V",153.1,526.3,175.6,187.3),
("PGA_I",352.3,0,297.5,340.5),("INT1_I",400.5,348.5,201.1,169.8),("INT2_I",336.7,526.3,145.1,180.9),("COMP_I",489.8,526.3,175.6,187.3),
("PGA_N",689,0,297.5,340.5),("INT1_N",737.2,348.5,201.1,169.8),("INT2_N",673.4,526.3,145.1,180.9),("COMP_N",826.5,526.3,175.6,187.3),
("LDO",1037.1,0,377.7,322.1),("CLK",1037.1,330.1,392.9,92.5),("BIAS",1037.1,442.6,104.9,143),("POR",1204.9,442.6,225.1,141.8),
("BG_X2",1465,0,881.1,810)]
BOX={n:(x+380,y+380,x+w+380,y+h+380) for n,x,y,w,h in PL}
BOX["EFUSE_RESERVE"]=(1780,2530,2244.46,2895.82)
BOX["SRAM12"]=(380,1230,2247.8,2301.6)
def ctr(n): b=BOX[n]; return ((b[0]+b[2])/2,(b[1]+b[3])/2)

# ---- Proposed pad plan: S23 W18 N25 E23 = 89 (count preserved) ----
# South pitch 100 (was 144 spread, sense pads misaligned to channels).
# East ADC test 8 -> 3 muxed test pads; 5 freed slots fund south LDO segment
# (ldo_vin/ldo_cpre/ldo_vout/ldo_avss + brk_s2). Repurpose = budget, NOT
# physical east location: east power pads would force ~2mm trunk across BG.
south=[("brk_s0","brk5","-","ring break W of analog segment"),("avss","avss","AVSS","analog ground"),
("v_sense_p","asig","SENSE_V_P","to PGA_V"),("v_sense_n","asig","SENSE_V_N","to PGA_V"),
("avdd","avdd","AVDD","analog supply 3.3V"),("i_sense_p","asig","SENSE_I_P","to PGA_I"),
("i_sense_n","asig","SENSE_I_N","to PGA_I"),("in_sense_p","asig","SENSE_N_P","to PGA_N"),
("in_sense_n","asig","SENSE_N_N","to PGA_N"),("brk_s1","brk5","-","sense|LDO-power segment break"),
("ldo_vin","asig*","LDO_VSW","NEW: ext Rpre 5ohm from AVDD board net; inrush 58.9mA"),
("ldo_cpre","asig*","LDO_VPRE","NEW: ext Cpre 100nF to AVSS"),
("ldo_vout","asig*","LDO_OUT","NEW: ext Cout 150nF to AVSS; 2.493V"),
("ldo_avss","avss","AVSS","NEW: dedicated cap/inrush return"),
("brk_s2","brk5","-","NEW: LDO-power|digital segment break"),
("dvss_s","dvss","DVSS","IO ground"),("rtc_clk","in_s","rtc_clk","digital"),("clk","in_c","clk","digital"),
("mclk","in_c","mclk","digital"),("rst_n","in_s","rst_n","digital PU"),("dvdd_s","dvdd","DVDD","IO supply"),
("vdd_s","vdd","VDD_CORE","core supply"),("vss_s","vss","VSS_CORE","core ground")]
pads=[]
for i,(n,k,sig,note) in enumerate(south):
    pads.append(dict(pad=n,side="S",kind=k,net=sig,x_um=412+100*i,y_um=26,status="NEW" if "NEW" in note else "keep",note=note))
# W/N/E kept from pad_plan.json at Mission138 DEF coords (origin, um)
kept="""W dvdd_w dvdd DVDD 26 448;W uart_rxd in_s uart_rxd 26 585;W uart_txd out uart_txd 26 722;W spi_sck out spi_sck 26 859;W spi_mosi out spi_mosi 26 996;W spi_miso in_c spi_miso 26 1133;W spi_cs_n0 out spi_cs_n[0] 26 1270;W spi_cs_n1 out spi_cs_n[1] 26 1407;W spi_cs_n2 out spi_cs_n[2] 26 1544;W spi_cs_n3 out spi_cs_n[3] 26 1681;W dvss_w dvss DVSS 26 1818;W vdd_w vdd VDD_CORE 26 1955;W vss_w vss VSS_CORE 26 2092;W relay_zc in_s relay_zc 26 2229;W relay_fb in_s relay_fb 26 2366;W relay_coil_set out relay_coil_set 26 2503;W relay_coil_reset out relay_coil_reset 26 2640;W cpu_fault out cpu_fault 26 2777"""
for r in kept.split(";"):
    s,n,k,sig,x,y=r.split(); pads.append(dict(pad=n,side=s,kind=k,net=sig,x_um=float(x),y_um=float(y),status="keep",note=""))
north=[("dvdd_n","dvdd","DVDD")]+[(f"lcd_seg{i}","out",f"lcd_seg[{i}]") for i in range(16)]+[(f"lcd_com{i}","out",f"lcd_com[{i}]") for i in range(4)]+[("lcd_pol","out","lcd_pol"),("dvss_n","dvss","DVSS"),("vdd_n","vdd","VDD_CORE"),("vss_n","vss","VSS_CORE")]
for i,(n,k,sig) in enumerate(north):
    pads.append(dict(pad=n,side="N",kind=k,net=sig,x_um=412+100*i,y_um=2924,status="keep",note=""))
east=[("dvdd_e","dvdd","DVDD","")]+[(f"lcd_seg{i}","out",f"lcd_seg[{i}]","") for i in range(16,32)]+[
("test_phi","out","TEST_PHI","was adc_phi1: mux phi1/phi2, ch sel"),("test_comp_clk","out","TEST_COMP_CLK","was adc_comp_clk1n: mux clk1n/clk2/latch_en"),
("test_bit","in_c","TEST_BIT","was v_bit: mux V/I/N bitstream (in test mode also inject)"),
("dvss_e","dvss","DVSS",""),("vdd_e","vdd","VDD_CORE",""),("vss_e","vss","VSS_CORE","")]
for i,(n,k,sig,note) in enumerate(east):
    pads.append(dict(pad=n,side="E",kind=k,net=sig,x_um=2924,y_um=397+90*i,status="repurposed-test" if note else "keep",note=note))
removed=[dict(pad=n,side="E",kind="out/in_c",net="-",x_um="",y_um="",status="REMOVED->south LDO segment",note="funds ldo pads+brk_s2; function via test mux")
         for n in ["adc_phi2","adc_comp_clk2","adc_latch_en","i_bit","in_bit"]]
assert len(pads)==89, len(pads)
from collections import Counter; assert Counter(p["side"] for p in pads)=={"S":23,"W":18,"N":25,"E":23}

# ---- Interface nets: every analog block port -> pad/digital/other block ----
# status: PLAN (route defined) / UNDECIDED / MISSING-BLOCK / TEST
N=[]
def net(name,src,dst,cls,status,route,note=""): N.append({"net":name,"source":src,"destination":dst,"class":cls,"status":status,"route":route,"note":note})
for ch in "VIN":
    p=f"PGA_{ch}"
    net(f"SENSE_{ch}_P/N",f"pad {ch.lower()}_sense_p/n",f"{p}.inp/vin (exact p/n pin assign TBD)","analog-in","PLAN","south escape straight N, pair together, AVSS guard both sides","PGA124 ports inp+vin: which is p/n/common-mode not documented in port list - confirm")
    net(f"PGA_{ch}_OUT",f"{p}.out",f"INT1_{ch}.vin","analog","PLAN","N in channel column, short","")
    net(f"INT1_{ch}_OUT",f"INT1_{ch}.out",f"INT2_{ch}.vx1","analog","PLAN","N in channel column","")
    net(f"INT2_{ch}_OUT/COMP_IN",f"INT2_{ch}.out",f"COMP_{ch}.inp/inn","analog","PLAN","E-W short at y~906-1093 die","diff/single-ended assign TBD")
    net(f"BITSTREAM_{ch}",f"COMP_{ch}.outp/outb","digital metrology (east logic) + test mux","digital","PLAN","N stub to interface ch y=1200, E to x=2320, N into logic; M4/M5 over SRAM edge only","outp vs outb: pick one, other terminate/test - TBD")
    net(f"VDAC_{ch}/VCM_{ch}","??? no DAC/ref-buffer block drawn",f"INT1/2_{ch}.vdac/vcm, COMP_{ch}.vrefcm","reference","MISSING-BLOCK","VREF trunk (below) to channel top, local DAC/buffer TBD","BG vout 1.216V alone does not define vdac/vcm levels")
    net(f"CLK_CH_{ch}","CLK132 cmdA/B divA/B chbr (+_b)",f"{p}.chp/chn/chbr(+_b), INT1/2 phi1/2(+b), COMP clk1n/clk2","clock","PLAN","interface ch W then S stub in inter-channel gap (see routes)","phase assign per block TBD; matched-length ch-to-ch")
    net(f"RST_{ch}","digital rst (bias_valid gated)",f"INT1/2_{ch}.rst/rstb","digital","PLAN","with clock bundle, shielded","")
    net(f"BIAS_CH_{ch}","BIAS132 pb_tail/pb_fold (+PGA pb_bias/bpb_*)",f"{p},INT1/2,COMP pb_t1/t2","bias","PLAN","S trunk y=1150 shielded, stubs S in gaps","PGA bpb_* vs pb_* two bias domains - source mapping TBD; COMP nb")
net("VREF_BG","BG_X2.vout/vbuf/vnotch","LDO.vref, POR.vref, VDAC/VCM gen (TBD), COMP vrefcm?","reference","PLAN","W in interface ch y=1225, AVSS shield both sides, S stubs","crosses middle stack in channel ABOVE blocks, not over BG/PGA; vbuf vs vout choice TBD")
net("BG_TRIM[55:0]","digital trim shadow reg (spill above stack)","BG_X2 sA/sbA[7:0] tA/tbA[5:0] sB/sbB tB/tbB","digital->analog","PLAN","S from spill logic x1850-2700 into BG N edge, M4/M5","56 lines; load from eFuse at boot; level/isolation AVDD-off TBD")
net("BG_CTRL","digital + CLK132","BG_X2 stA/stbA stB/stbB sch/schb ph1-3 cks1-3/cksb cksh/b bch/b ckq1-3/ckqb ckqh/b","clock/ctrl","PLAN","E guard ch x=1827 N-S, stubs E into BG W edge","bch/bchb pin x481/484.2 in BG local (M140) - assembly must honour")
net("BG_BIAS_FEED","BIAS132? / BG internal","BG_X2 ibpA/ibnA icp1A/icn2A ibpB/ibnB icp1B/icn2B","bias","UNDECIDED","TBD","startup feed root-cause net (nb overshoot history); source/termination not in port docs")
net("LDO_VSW","pad ldo_vin (ext Rpre 5ohm)","LDO.vsw","power","PLAN","S escape straight N x=1412 die, wide M5","pad cell current/ESD for 58.9mA inrush UNVERIFIED")
net("LDO_VPRE","pad ldo_cpre (ext Cpre 100nF)","LDO.vpre","power","PLAN","S escape x=1512, wide M5","")
net("LDO_OUT","LDO.out","pad ldo_vout (ext Cout 150nF) + AFE rail?","power","UNDECIDED","S escape x=1612; OPTION B west trunk y=400 to PGA/INT/COMP vdd","RAIL FREEZE: 2.493V feeds AFE? AFE decks 3.3V - if yes AFE requal at 2.493V")
net("AVDD","pad avdd","BG/PGA/INT/COMP/LDO.vdd/CLK/BIAS/POR vdd (OPTION A)","power","PLAN","E-W trunk y=405 die M5 wide, N stubs in gaps","if OPTION B, AFE vdd=LDO_OUT and AVDD feeds BG/LDO-EA/CLK/BIAS/POR only")
net("AVSS","pad avss + ldo_avss","all analog vss + guards/shields","power","PLAN","E-W trunk y=430 + shield rails","star to DVSS/VSS off-chip only; on-chip domain ESD clamp TBD")
net("DVDD/DVSS","pads dvdd_*/dvss_* (4 sides)","IO ring only","power","PLAN","pad ring","separate from AVDD/AVSS and core (owner-confirmed separate supplies)")
net("VDD_CORE/VSS_CORE","pads vdd_*/vss_* (4 sides)","digital logic + SRAM12","power","PLAN","PDN grid (M138 PDN broken, redo obstruction-aware)","SRAM on core supply assumed - confirm macro supply pins")
net("POR_OUT","POR132.por_out","digital bias_valid FSM","digital","PLAN","N from POR to spill/interface logic x=1700","async kill path, no clock gating")
net("BO_VALID","POR132.bo_valid","digital bias_valid FSM","digital","PLAN","with POR_OUT","bias_valid=por AND bo AND dwell (M094); gates conversion/relay/DLMS/cal")
net("POR_NT1","BG_X2? nt1","POR132.nt1","analog","UNDECIDED","TBD","nt1 export flagged M132; source pin on BG140_X2 port list absent")
net("CLK_EN/M","digital clk ctrl","CLK132.en/m, CLK132.v16 ???","digital","UNDECIDED","S from spill logic into CLK N edge","v16 source flagged M132 (1.6V?); en=0 safe state verified")
net("CLK_BIAS","BIAS132 pb/nb?","CLK132.pb/nb","bias","PLAN","short S-N in middle stack","iref centring 10-12.5uA DLL decision owed; iref18 incompatible (M139)")
net("BIAS_NB_CASCN","BIAS132.nb_cascn","INT1/2 nb_cascn, LDO.nb_cascn","bias","PLAN","with BIAS_CH trunk","k2 nb_cascn 1.82-2.52V acceptance owed (M139)")
net("LDO_BIAS","BIAS132 pb_tail/pb_fold","LDO.pb_tail/pb_fold","bias","PLAN","short in middle stack","LDO gc/gp/gpre/ns are internal nodes exposed as ports - tie-off/no-connect at assembly TBD")
net("EFUSE_IF","digital north logic","EFUSE_RESERVE addr/data/ctrl (SPI 256x8 candidate)","digital","PLAN","short N-E in north logic","macro unqualified, 5V domain; VPP/prog pad MISSING - test-pad reuse or new pad TBD")
net("TRIM_LOAD","EFUSE_IF read data","BG_TRIM shadow reg + cal regs","digital","PLAN","north logic -> E logic -> spill reg","boot sequence vs bias_valid TBD")
net("TEST_MUX","digital test ctrl","test_phi/test_comp_clk/test_bit pads","test","PLAN","E logic to E pads","production depopulate option; mux must not load bitstream in normal mode")

# ---- Escape/trunk routes (die um polylines) ----
R=[]
def route(name,cls,pts,width,layer,note=""): R.append({"route":name,"class":cls,"points_um":pts,"width_um":width,"layer":layer,"note":note})
route("sense_V_escape","analog-in",[[612,376],[612,430],[544,430]],4,"M4/M5 pair+guard","pad centres 612/712 to PGA_V centre 544")
route("sense_I_escape","analog-in",[[912,376],[912,430],[881,430]],4,"M4/M5 pair+guard","")
route("sense_N_escape","analog-in",[[1112,376],[1112,430],[1218,430]],4,"M4/M5 pair+guard","in_n pad 1212, 150um from ldo_vin 1412, brk_s1 between")
route("ldo_vin_escape","power",[[1412,376],[1412,430],[1560,430]],20,"M5","into LDO S edge (1417-1795,380-702)")
route("ldo_cpre_escape","power",[[1512,376],[1512,450]],20,"M5","")
route("ldo_vout_escape","power",[[1612,376],[1612,450]],20,"M5","OPTION B west trunk branch y=400 UNDECIDED")
route("avdd_trunk","power",[[812,376],[812,405],[400,405],[2700,405]],15,"M5","stubs N in inter-block gaps")
route("avss_trunk_shield","power",[[512,376],[512,430],[400,430],[2700,430]],15,"M5","also VREF/clock shield rails")
route("clk_trunk_north","clock",[[1550,802],[1550,1210],[712,1210]],6,"M4/M5 shielded","up BIAS|POR gap x1522-1585, W in interface ch; NO crossing over PGA/INT/BG interiors")
route("clk_stub_V","clock",[[712,1210],[712,720]],4,"M4/M5 shielded","V|I inter-channel gap x693-732")
route("clk_stub_I","clock",[[1050,1210],[1050,720]],4,"M4/M5 shielded","I|N gap x1030-1069")
route("clk_stub_N","clock",[[1390,1210],[1390,720]],4,"M4/M5 shielded","N|middle guard x1366-1417")
route("clk_bg_guard","clock",[[1810,756],[1827,756],[1827,1150],[1845,1150]],4,"M4/M5 shielded","middle|BG guard x1810-1845")
route("vref_trunk","reference",[[1900,1190],[1900,1225],[600,1225]],6,"M5 AVSS-shielded","above middle stack/channels in interface ch, stubs S at COMP x centres 528/865/1201")
route("bitstream_V","digital",[[528,1093],[528,1200],[2320,1200],[2320,1400]],3,"M4","E in interface ch to east logic")
route("bitstream_I","digital",[[865,1093],[865,1200]],3,"M4","joins E trunk, separate track y=1195")
route("bitstream_N","digital",[[1201,1093],[1201,1190]],3,"M4","separate track y=1190")
route("bias_trunk","bias",[[1470,965],[1470,1150],[500,1150]],4,"M5 shielded","stubs S in gaps with clock bundle, shield between")
route("por_bo_north","digital",[[1700,965],[1700,1210],[2100,1210]],3,"M4","to bias_valid FSM in spill/east logic")
route("trim_south","digital",[[2300,1230],[2300,1190]],2,"M4/M5 x56","spill reg (y965-1190 above stack/BG-NW) S into BG N edge; bus, not single wire")
route("efuse_if","digital",[[2100,2530],[2100,2400],[2400,2400]],3,"M3/M4","reserve S edge to north/east logic")

# clock-crossing check: segment vs sensitive block interiors (shrink 2um)
def seg_hits(p,q,b):
    x1,y1=p; x2,y2=q; bx1,by1,bx2,by2=[b[0]+2,b[1]+2,b[2]-2,b[3]-2]
    if x1==x2: return bx1<x1<bx2 and max(min(y1,y2),by1)<min(max(y1,y2),by2)
    if y1==y2: return by1<y1<by2 and max(min(x1,x2),bx1)<min(max(x1,x2),bx2)
    return None
sens=[n for n, *_ in PL if n.startswith(("PGA","INT","COMP","BG"))]
checks=[]
for r in R:
    if r["class"]!="clock": continue
    hits=[s for s in sens for p,q in zip(r["points_um"],r["points_um"][1:]) if seg_hits(p,q,BOX[s])]
    checks.append(dict(route=r["route"],crosses_sensitive=hits,result="PASS" if not hits else "FAIL"))
# pad pitch / alignment checks
sp=[p for p in pads if p["side"]=="S"]; pitch=min(b["x_um"]-a["x_um"] for a,b in zip(sp,sp[1:]))
checks.append(dict(route="south_pitch",crosses_sensitive=[],result=f"min pitch {pitch}um >=75 pad width: {'PASS' if pitch>=75 else 'FAIL'}"))
checks.append(dict(route="ldo_vs_sense_gap",crosses_sensitive=[],result="in_sense_n x1212 to ldo_vin x1412 =200um with brk_s1 between: PASS (plan)"))
checks.append(dict(route="pad_count",crosses_sensitive=[],result=f"S23+W18+N25+E23={len(pads)} PASS"))

out=dict(mission="143C",die_um=3300,core_um=[380,380,2920,2920],pads=pads,removed_pads=removed,
         interface_nets=N,routes=R,checks=checks,blocks={k:list(v) for k,v in BOX.items()},
         undecided=[n["net"] for n in N if n["status"] in("UNDECIDED","MISSING-BLOCK")])
json.dump(out,open(os.path.join(HERE,"pin_map.json"),"w"),indent=1)
with open(os.path.join(HERE,"pin_map.csv"),"w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=["pad","side","kind","net","x_um","y_um","status","note"]); w.writeheader(); w.writerows(pads+removed)
with open(os.path.join(HERE,"interface_nets.csv"),"w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=["net","source","destination","class","status","route","note"]); w.writeheader(); w.writerows(N)
with open(os.path.join(HERE,"escape_routes.csv"),"w",newline="") as f:
    w=csv.writer(f); w.writerow(["route","class","points_um","width_um","layer","note"])
    for r in R: w.writerow([r["route"],r["class"],json.dumps(r["points_um"]),r["width_um"],r["layer"],r["note"]])
print(f"pads={len(pads)} nets={len(N)} routes={len(R)} undecided={out['undecided']}")
for c in checks: print(c)

# ---- drawing ----
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
fig,ax=plt.subplots(figsize=(13,13))
ax.add_patch(Rectangle((0,0),3300,3300,fill=False,lw=2)); ax.add_patch(Rectangle((380,380),2540,2540,fill=False,ls="--",color="gray"))
cols=dict(analog="#cfe8cf",sram="#dbe4f5",reserve="#f5d6d6")
for n,b in BOX.items():
    c=cols["sram" if n=="SRAM12" else "reserve" if n=="EFUSE_RESERVE" else "analog"]
    ax.add_patch(Rectangle((b[0],b[1]),b[2]-b[0],b[3]-b[1],facecolor=c,edgecolor="k",lw=.7))
    ax.text((b[0]+b[2])/2,(b[1]+b[3])/2,n,ha="center",va="center",fontsize=7)
ax.add_patch(Rectangle((380,1190),2540,40,facecolor="#fff3b0",alpha=.7)); ax.text(1650,1210,"INTERFACE CHANNEL y1190-1230",ha="center",fontsize=7)
for p in pads:
    x,y=p["x_um"],p["y_um"]
    if p["side"]=="S": ax.add_patch(Rectangle((x-30,26),60,350,facecolor="#ffb3b3" if "ldo" in p["pad"] else "#e8e8e8",edgecolor="k",lw=.4))
    elif p["side"]=="N": ax.add_patch(Rectangle((x-30,2924),60,350,facecolor="#e8e8e8",edgecolor="k",lw=.4))
    elif p["side"]=="W": ax.add_patch(Rectangle((26,y-30),350,60,facecolor="#e8e8e8",edgecolor="k",lw=.4))
    else: ax.add_patch(Rectangle((2924,y-30),350,60,facecolor="#b3d9ff" if "test" in p["pad"] else "#e8e8e8",edgecolor="k",lw=.4))
    if p["side"]=="S": ax.text(x,200,p["pad"],rotation=90,ha="center",va="center",fontsize=6)
rcol={"clock":"red","reference":"purple","power":"orange","digital":"blue","bias":"brown","analog-in":"green"}
for r in R:
    pts=r["points_um"]; ax.plot([p[0] for p in pts],[p[1] for p in pts],color=rcol.get(r["class"],"k"),lw=1.6 if r["class"] in("clock","power") else 1.1)
ax.set_xlim(0,3300); ax.set_ylim(0,3300); ax.set_aspect("equal")
ax.set_title("Mission143C interface/escape plan (DEF-level, NOT routed GDS)\nred=clock purple=VREF orange=power blue=digital brown=bias green=sense; pink=LDO pads blue=test pads",fontsize=10)
plt.tight_layout(); plt.savefig(os.path.join(HERE,"interface143c.png"),dpi=150); print("png ok")
