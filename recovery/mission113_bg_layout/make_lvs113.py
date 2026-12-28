"""Augmented as-laid LVS netlist: drawn subset of bg111_r2s15 + dummies.
Total-W form (LVS combine). SNC bulk=vss as laid (schematic ssc1/ssc2:
retained discrepancy, see REPORT)."""
import pathlib
M=pathlib.Path(__file__).parent
devs=[]  # name, D,G,S,B, type, W, L
def fet(n,d,g,s,b,t,w,l): devs.append(f"M{n} {d} {g} {s} {b} {t} w={w}u l={l}u")
for i,n in [(1,4),(2,4),(3,4),(6,4),(9,2),(7,9),(8,13)]:
    fet(f'mp{i}',f'x{i}','pg','vdd','vdd','pfet_03v3',18*n,6)
fet('mpdum','vdd','vdd','vdd','vdd','pfet_03v3',36,6)
for i,n,d in [(1,4,'nt1'),(2,4,'nt2'),(3,4,'vref'),(6,4,'nn'),(9,2,'nb'),(7,9,'ibn'),(8,13,'icn2')]:
    s={1:'cx1',2:'cx2',3:'cx3',6:'x6',9:'x9',7:'x7',8:'x8'}[i]
    fet(f'mc{i}',d,'vbc',s,s,'pfet_03v3',18*n,3)
    fet(f'mcdum{i}',s,s,s,s,'pfet_03v3',36,3)
for nm,d,g,s in [('dem11','cx1','ph1','x1'),('dem21','cx2','ph2','x1'),('dem31','cx3','ph3','x1'),
                 ('dem12','cx2','ph1','x2'),('dem22','cx3','ph2','x2'),('dem32','cx1','ph3','x2'),
                 ('dem13','cx3','ph1','x3'),('dem23','cx1','ph2','x3'),('dem33','cx2','ph3','x3')]:
    fet(nm,d,g,s,s,'pfet_03v3',4,0.5)
for i in (1,2,3): fet(f'demdum{i}',f'x{i}',f'x{i}',f'x{i}',f'x{i}','pfet_03v3',4,0.5)
fet('mn0','nn','nn','vss','vss','nfet_03v3',12,2)
fet('mn1','y1','nn','vss','vss','nfet_03v3',26.4,2)
fet('mn2','y2','nn','vss','vss','nfet_03v3',52.8,2)
fet('mnc1','ibp','nb','y1','vss','nfet_03v3',26.4,1)
fet('mnc2','icp1','nb','y2','vss','nfet_03v3',52.8,1)
fet('sin1','snd1','gsin1','stt','stt','pfet_03v3',224,5.6)
fet('sin2','snd2','gsin2','stt','stt','pfet_03v3',224,5.6)
fet('sindum','stt','stt','stt','stt','pfet_03v3',28,5.6)
fet('sfd1','snd1','nn','vss','vss','nfet_03v3',80,16)
fet('sfd2','snd2','nn','vss','vss','nfet_03v3',80,16)
fet('snc1','sna','nb','ssc1','vss','nfet_03v3',56,16)   # bulk as-laid
fet('snc2','pgd','nb','ssc2','vss','nfet_03v3',56,16)
fet('spref','snb','snb','vdd','vdd','pfet_03v3',40,2)
fet('spout','sno','snb','vdd','vdd','pfet_03v3',40,2)
fet('spc1','sna','sna','snb','snb','pfet_03v3',160,2)
fet('spdumB','snb','snb','snb','snb','pfet_03v3',20,2)
fet('spc2','pg','sna','sno','sno','pfet_03v3',160,2)
fet('spdumC','sno','sno','sno','sno','pfet_03v3',20,2)
fet('mvb1','xb','xb','vdd','vdd','pfet_03v3',24,2)
fet('mvb2','vbc','vbc','xb','xb','pfet_03v3',24,1)
fet('mvb2dum','xb','xb','xb','xb','pfet_03v3',12,1)
fet('mnb1','nb','nb','yb','vss','nfet_03v3',12,1)
fet('mnb2','yb','yb','vss','vss','nfet_03v3',12,2)
fet('stail','stt','pg','vdd','vdd','pfet_03v3',39.2,2)
fet('vdddumL2','vdd','vdd','vdd','vdd','pfet_03v3',51.6,2)  # sp+mvb+stail dummies combined
fet('outd','pg','pg','pgd','vss','nfet_03v3',10,1)
fet('vssdumL2','vss','vss','vss','vss','nfet_03v3',25.2,2)
fet('vssdumL1','vss','vss','vss','vss','nfet_03v3',45.2,1)
fet('vssdumL16','vss','vss','vss','vss','nfet_03v3',48,16)
# PNP C B E ; dummy emitter vss
devs.append("Qq1 vss vss nt1 pnp_05p00x05p00 AE=25P PE=20U AB=41.9904P PB=25.92U AC=41.9904P PC=25.92U NE=1")
devs.append("Qq2 vss vss e2 pnp_05p00x05p00 AE=200P PE=160U AB=41.9904P PB=25.92U AC=41.9904P PC=25.92U NE=8")
devs.append("Qq3 vss vss e3 pnp_05p00x05p00 AE=25P PE=20U AB=41.9904P PB=25.92U AC=41.9904P PC=25.92U NE=1")
devs.append("Qqdum vss vss vss pnp_05p00x05p00 AE=50P PE=40U AB=41.9904P PB=25.92U AC=41.9904P PC=25.92U NE=2")
# resistors (drawn lengths; series segments combine in LVS)
devs.append("R1 nt2 e2 vdd 9975 ppolyf_u L=57U W=2U")

devs.append("R2a vref e3a vdd 80661 ppolyf_u L=460.92U W=2U")
devs.append("Rdum vdd vdd vdd 853.393954918 ppolyf_u L=19.506147541U W=8U")  # 4 dummy segs combined
devs.append("R2b e3a e3 vdd 14204.3 pplus_u L=153.56U W=2U")
devs.append("R2bdum vdd vdd vdd 887.76875 pplus_u L=19.195U W=4U")
nets=['vdd','vss','pg','vbc','nb','nn','x1','x2','x3','x6','x7','x8','x9',
 'cx1','cx2','cx3','nt1','nt2','vref','e2','e3','e3a','ibn','icn2','ibp','icp1',
 'y1','y2','xb','yb','stt','snd1','snd2','gsin1','gsin2','ssc1','ssc2','sna',
 'pgd','snb','sno','ph1','ph2','ph3']
out=["* Mission113 augmented as-laid subset of bg111_r2s15 + dummies",
     ".subckt BG113_CORE "+" ".join(nets)]+devs+[".ends BG113_CORE",""]
(M/'bg113_schem_augmented.spice').write_text("\n".join(out))
print(len(devs),'devices')
