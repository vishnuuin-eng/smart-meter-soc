#!/usr/bin/env python3
"""Standalone ref_buf check (milestone 5x): op offsets + supply at
tt/ss/ff, and phi2-style charge-dump recovery on vcm (1.5pF cap
slammed between 2.45V and vcm at 819.2kHz ~ 650fC/cycle class).
"""
import subprocess, os, sys
HERE=os.path.dirname(os.path.abspath(__file__))
PDK="/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
MOS={"tt":"typical","ss":"ss","ff":"ff"}
def deck(corner,body,name):
    txt=(f"ref_buf {corner}\n.include {PDK}/design.ngspice\n"
         f".lib {PDK}/sm141064.ngspice {MOS[corner]}\n.options temp=25\n"
         ".include ref_buf.spice\n"
         "Vdd vdd 0 3.3\nXref vdd 0 vdacp vcm vdacn ref_buf\n"+body)
    open(os.path.join(HERE,name),"w").write(txt)
    r=subprocess.run(["ngspice","-b",name],cwd=HERE,capture_output=True,text=True,timeout=600)
    return r.stdout+r.stderr
for c in ["tt","ss","ff"]:
    log=deck(c,".op\n.control\nrun\nprint v(vdacp) v(vcm) v(vdacn) i(vdd) v(xref.pb_tail) v(xref.pb_fold)\n.endc\n.end\n",f"tb_ref_buf_op_{c}.spice")
    print(c,[l for l in log.splitlines() if "=" in l and ("v(" in l or "i(" in l)])
# charge dump: cap 1.5p top plate switched 2.45V (phi1) -> vcm (phi2)
body=""".model swmod sw(vt=0.5 vh=0.05 ron=20 roff=1e10)
Vhi vhi 0 2.45
Cslam ns 0 1.5p
S1 ns vhi phi1 0 swmod
S2 ns vcm phi2 0 swmod
Vphi1 phi1 0 PULSE(0 3.3 0 2n 2n 0.534057617u 1.220703125u)
Vphi2 phi2 0 PULSE(0 3.3 0.610351562u 2n 2n 0.534057617u 1.220703125u)
.tran 1n 200u
.control
run
set filetype=ascii
write ref_buf_slam_tt.raw v(vcm) v(vdacp) i(vdd)
.endc
.end
"""
log=deck("tt",body,"tb_ref_buf_slam_tt.spice")
print("slam log tail:",log[-300:])
