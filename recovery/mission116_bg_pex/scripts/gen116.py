#!/usr/bin/env python3
"""Mission116: BG115 PEX post-layout sim, collapse isolation, PVT.
Variants (tt27 first):
 A schem_full   : bg111_r2s15 schematic (anchor, startup+chop static)
 B schem_subset : augmented as-laid subset, no PEX caps (113 ties)
 C pex_asis     : BG115 PEX, 113 ties/seeds (reproduce collapse?)
 D pex+mvbn     : + missing vbc sink Xmvbn only
 E pex+caps     : + Cvref7p/Cpg3p/Cnb1p only
 F pex+seed2    : + XRseed2 only
 G pex+all_ext  : + mvbn+seed2+caps+clamp (all not-drawn static pieces)
 H subset+mvbn  : B+mvbn (caps-free check)
PVT on G (and B for ref): tt/ss/ff x -40/27/105 @3.3, plus tt27/ss105/ff-40 @3.0/3.6
Dynamic: G with DEM phases pulsing + external chop switches, tt27/ss105/ff-40.
"""
import os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DECKS=os.path.join(ROOT,'decks'); os.makedirs(DECKS,exist_ok=True)
PDK='/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice'
SRC=os.path.join(ROOT,'src')
CORN={'tt':('typical','bjt_typical','res_typical','mimcap_typical'),
      'ss':('ss','bjt_ss','res_ss','mimcap_ss'),
      'ff':('ff','bjt_ff','res_ff','mimcap_ff')}
def head(corn,temp):
    libs='\n'.join(f'.lib {PDK}/sm141064.ngspice {x}' for x in CORN[corn])
    return f""".include {PDK}/design.ngspice
.param sw_stat_mismatch=0
.param sw_stat_global=0
.param fnoicor=1
{libs}
.options temp={temp} itl1=500 reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12
"""
LOADS="""Xldp1 ibp ibp vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldp2 icp1 icp1 vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldn1 ibn ibn 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Xldn2 icn2 icn2 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Rref vref 0 100meg
"""
SEEDS="""Bseed1 vdd nt1 I={1.7u*(v(vref)<1.0)}
Bseed2 vdd nt2 I={1.7u*(v(vref)<1.0)}
Bseed3 vdd vref I={0.57u*(v(vref)<1.0)}
"""
EXT={
 'mvbn':"Xmvbn vbc vdd 0 0 nfet_03v3 w=0.5u l=30u m=1 par=1\n",
 'caps':"XCvref vref 0 cap_mim_2f0_m3m4_noshield c_length=70u c_width=50u\nXCpg pg vdd cap_mim_2f0_m3m4_noshield c_length=50u c_width=30u\nXCnb nb 0 cap_mim_2f0_m3m4_noshield c_length=100u c_width=5u\n",
 'seed2':"XRseed2 vref nt1 0 ppolyf_u_3k r_length=345u r_width=1u\n",
 'clamp':"Xclamp1 clm clm vdd vdd pfet_03v3 w=0.5u l=1u m=1 par=1\nXclamp2 pg pg clm clm pfet_03v3 w=0.5u l=1u m=1 par=1\n",
}
def core_deck(name,inc,ext=(),corn='tt',temp=27,vdd=3.3,dyn=False,seeds=True):
    ph = ("""Vph1 ph1 0 PULSE(0 %s 13.2208u 5n 5n 25.6417u 39.0625u)
Vph2 ph2 0 PULSE(%s 0 13.0208u 5n 5n 13.2208u 39.0625u)
Vph3 ph3 0 PULSE(%s 0 26.0417u 5n 5n 13.2208u 39.0625u)
Vch ch 0 PULSE(0 %s 9.76563u 2n 2n 19.5313u 39.0625u)
Vchb chb 0 PULSE(%s 0 9.76563u 2n 2n 19.5313u 39.0625u)
"""%(vdd,vdd,vdd,vdd,vdd)) if dyn else f"Vph1 ph1 0 {vdd}\nVph2 ph2 0 0\nVph3 ph3 0 {vdd}\n"
    # chop ties: static straight; dynamic external switches
    if dyn:
        chop="""Xchi1n nt2 ch gsin1 0 nfet_03v3 w=1u l=0.5u m=1 par=1
Xchi1p nt2 chb gsin1 vdd pfet_03v3 w=2u l=0.5u m=1 par=1
Xchi2n nt1 chb gsin1 0 nfet_03v3 w=1u l=0.5u m=1 par=1
Xchi2p nt1 ch gsin1 vdd pfet_03v3 w=2u l=0.5u m=1 par=1
Xchi3n nt1 ch gsin2 0 nfet_03v3 w=1u l=0.5u m=1 par=1
Xchi3p nt1 chb gsin2 vdd pfet_03v3 w=2u l=0.5u m=1 par=1
Xchi4n nt2 chb gsin2 0 nfet_03v3 w=1u l=0.5u m=1 par=1
Xchi4p nt2 ch gsin2 vdd pfet_03v3 w=2u l=0.5u m=1 par=1
Xchb1n snd1 ch ssc1 0 nfet_03v3 w=10u l=0.5u m=1 par=1
Xchb2n snd2 chb ssc1 0 nfet_03v3 w=10u l=0.5u m=1 par=1
Xchb3n snd2 ch ssc2 0 nfet_03v3 w=10u l=0.5u m=1 par=1
Xchb4n snd1 chb ssc2 0 nfet_03v3 w=10u l=0.5u m=1 par=1
Xchd1 gsin1 chb gsin1 0 nfet_03v3 w=0.5u l=0.5u m=1 par=1
Xchd2 gsin2 chb gsin2 0 nfet_03v3 w=0.5u l=0.5u m=1 par=1
Cnt1 nt1 0 20p
Cnt2 nt2 0 20p
"""
        ties="gsin1 gsin2 ssc1 ssc2"
    else:
        chop=""; ties="nt2 nt1 snd1 snd2"
    body=f"""m116_{name}
{head(corn,temp)}.include {inc}
Vdd vdd 0 PWL(0 0 10u {vdd})
{ph}Xbg vdd 0 pg vbc nb nn x1 x2 x3 x6 x7 x8 x9 cx1 cx2 cx3 nt1 nt2 vref
+ e2 e3 e3a ibn icn2 ibp icp1 y1 y2 xb yb stt snd1 snd2 {ties}
+ sna pgd snb sno ph1 ph2 ph3 BG115_CORE
{chop}{LOADS}{SEEDS if seeds else ''}{''.join(EXT[e] for e in ext)}.ic v(vref)=1.19 v(nt1)=0.71 v(nt2)=0.71 v(pg)=2.36 v(nb)=0.9 v(vbc)=1.7 v(nn)=0.67
.control
tran 0.5u 3m uic
meas tran vref_end FIND v(vref) AT=2.9m
meas tran vref_avg AVG v(vref) FROM=2.5m TO=3m
meas tran vref_pp PP v(vref) FROM=2.5m TO=3m
meas tran idd_end FIND i(vdd) AT=2.9m
meas tran nt1_end FIND v(nt1) AT=2.9m
meas tran nt2_end FIND v(nt2) AT=2.9m
meas tran pg_end FIND v(pg) AT=2.9m
meas tran vbc_end FIND v(vbc) AT=2.9m
meas tran nb_end FIND v(nb) AT=2.9m
.endc
.end
"""
    open(os.path.join(DECKS,name+'.spice'),'w').write(body)
def schem_full(name,corn='tt',temp=27,vdd=3.3):
    body=f"""m116_{name}
{head(corn,temp)}.include {SRC}/bg111_r2s15.spice
Vdd vdd 0 PWL(0 0 10u {vdd})
Vph1 ph1 0 {vdd}
Vph2 ph2 0 0
Vph3 ph3 0 {vdd}
Vch ch 0 {vdd}
Vchb chb 0 0
Xbg vdd 0 vref ibp ibn icp1 icn2 ph1 ph2 ph3 ch chb bg111_r2s15
{LOADS}.control
tran 0.5u 3m
meas tran vref_end FIND v(vref) AT=2.9m
meas tran vref_avg AVG v(vref) FROM=2.5m TO=3m
meas tran idd_end FIND i(vdd) AT=2.9m
.endc
.end
"""
    open(os.path.join(DECKS,name+'.spice'),'w').write(body)

PEX=f"{SRC}/bg115_magic_pex.spice"; SUB=f"{SRC}/bg115_subset_ngspice.spice"
schem_full('A_schem_full_tt27')
core_deck('B_schem_subset_tt27',SUB)
core_deck('C_pex_asis_tt27',PEX)
core_deck('D_pex_mvbn_tt27',PEX,('mvbn',))
core_deck('E_pex_caps_tt27',PEX,('caps',))
core_deck('F_pex_seed2_tt27',PEX,('seed2',))
core_deck('G_pex_all_ext_tt27',PEX,('mvbn','caps','seed2','clamp'))
core_deck('H_subset_mvbn_tt27',SUB,('mvbn',))
core_deck('I_subset_all_ext_tt27',SUB,('mvbn','caps','seed2','clamp'))
# PVT on G + I ref
for corn in ('tt','ss','ff'):
    for temp in (-40,27,105):
        core_deck(f'G_pvt_{corn}{temp}',PEX,('mvbn','caps','seed2','clamp'),corn,temp)
        core_deck(f'I_pvt_{corn}{temp}',SUB,('mvbn','caps','seed2','clamp'),corn,temp)
for corn,temp in (('tt',27),('ss',105),('ff',-40)):
    for vdd in (3.0,3.6):
        core_deck(f'G_pvt_{corn}{temp}_v{vdd}',PEX,('mvbn','caps','seed2','clamp'),corn,temp,vdd)
# dynamic DEM+chop external
for corn,temp in (('tt',27),('ss',105),('ff',-40)):
    core_deck(f'G_dyn_{corn}{temp}',PEX,('mvbn','caps','seed2','clamp'),corn,temp,3.3,True)
    core_deck(f'I_dyn_{corn}{temp}',SUB,('mvbn','caps','seed2','clamp'),corn,temp,3.3,True)
print('decks',len(os.listdir(DECKS)))

# --- startup external (not drawn) variants ---
STARTUP="""Xsup st 0 vdd vdd pfet_03v3 w=0.5u l=20u m=1 par=1
Xsdet st vref ddet 0 nfet_03v3 w=20u l=1u m=1 par=1
XRddet ddet 0 0 ppolyf_u_3k r_length=10u r_width=1u
Xseedd seedp seedp seedm seedm nfet_03v3 w=10u l=1u m=1 par=1
XRseedpg pg seedp 0 ppolyf_u_3k r_length=1000u r_width=1u
Xsseed seedm st 0 0 nfet_03v3 w=0.5u l=8u m=1 par=1
Xinvp stb st vdd vdd pfet_03v3 w=2u l=1u m=1 par=1
Xinvn stb st 0 0 nfet_03v3 w=1u l=1u m=1 par=1
XRseedA vdd seedA 0 ppolyf_u_3k r_length=125u r_width=1u
XseedA nt1 stb seedA seedA pfet_03v3 w=4u l=1u m=1 par=1
XRseedB vdd seedB 0 ppolyf_u_3k r_length=125u r_width=1u
XseedB nt2 stb seedB seedB pfet_03v3 w=4u l=1u m=1 par=1
XRseedC vdd seedC 0 ppolyf_u_3k r_length=375u r_width=1u
XseedC vref stb seedC seedC pfet_03v3 w=4u l=1u m=1 par=1
XCst st 0 cap_mim_2f0_m3m4_noshield c_length=25u c_width=5u
"""
EXT['startup']=STARTUP
# regenerate G-family with startup included (rename G2/I2), PVT/dynamic on G2
core_deck('J_pex_startup_tt27',PEX,('startup',))
core_deck('K_subset_startup_tt27',SUB,('startup',))
core_deck('L_pex_mvbn_startup_tt27',PEX,('mvbn','startup'))
core_deck('G2_pex_all_startup_tt27',PEX,('mvbn','caps','seed2','clamp','startup'))
core_deck('I2_subset_all_startup_tt27',SUB,('mvbn','caps','seed2','clamp','startup'))
for corn in ('tt','ss','ff'):
    for temp in (-40,27,105):
        core_deck(f'G2_pvt_{corn}{temp}',PEX,('mvbn','caps','seed2','clamp','startup'),corn,temp)
        core_deck(f'I2_pvt_{corn}{temp}',SUB,('mvbn','caps','seed2','clamp','startup'),corn,temp)
for corn,temp in (('tt',27),('ss',105),('ff',-40)):
    for vdd in (3.0,3.6):
        core_deck(f'G2_pvt_{corn}{temp}_v{vdd}',PEX,('mvbn','caps','seed2','clamp','startup'),corn,temp,vdd)
    core_deck(f'G2_dyn_{corn}{temp}',PEX,('mvbn','caps','seed2','clamp','startup'),corn,temp,3.3,True)
    core_deck(f'I2_dyn_{corn}{temp}',SUB,('mvbn','caps','seed2','clamp','startup'),corn,temp,3.3,True)
print('decks total',len(os.listdir(DECKS)))

# --- final: no ideal B-seeds, real startup external ---
ALL=('mvbn','caps','seed2','clamp','startup')
core_deck('G3_pex_all_startup_noseed_tt27',PEX,ALL,seeds=False)
core_deck('I3_subset_all_startup_noseed_tt27',SUB,ALL,seeds=False)
for corn in ('tt','ss','ff'):
    for temp in (-40,27,105):
        core_deck(f'G3_pvt_{corn}{temp}',PEX,ALL,corn,temp,seeds=False)
        core_deck(f'I3_pvt_{corn}{temp}',SUB,ALL,corn,temp,seeds=False)
for corn,temp in (('tt',27),('ss',105),('ff',-40)):
    for vdd in (3.0,3.6):
        core_deck(f'G3_pvt_{corn}{temp}_v{vdd}',PEX,ALL,corn,temp,vdd,seeds=False)
    core_deck(f'G3_dyn_{corn}{temp}',PEX,ALL,corn,temp,3.3,True,seeds=False)
    core_deck(f'I3_dyn_{corn}{temp}',SUB,ALL,corn,temp,3.3,True,seeds=False)
print('decks final',len(os.listdir(DECKS)))
