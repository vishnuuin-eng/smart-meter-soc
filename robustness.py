"""Robustness tests for metrology_v3 RTL: harmonics, DC offset, low PF.

Generates quantised 18-bit sample streams (FS=6400 Hz, 128 samples/cycle,
WINDOW=12800 samples = 100 cycles), computes expected sums two ways:
  (a) physical truth from float samples over the same window, and
  (b) an exact RTL model (quantisation + 32-sample Q delay buffer with
      zero fill) so RTL-vs-model error isolates implementation error.
Runs the Icarus testbench per scenario and reports errors + PPA context.
"""
import math, subprocess, os, re, sys

FS = 6400; N = 12800; QDELAY = 32
VPK = 100000.0   # code peak for 230 Vrms
IPK = 45000.0    # code peak for 10 Arms
VPK_V = 230*math.sqrt(2); IPK_A = 10*math.sqrt(2)
HERE = os.path.dirname(os.path.abspath(__file__))
TBDIR = os.path.join(HERE, "tb")

def waveform(freq, pf, lag, vh, ih, dcv, dci):
    """vh/ih: list of (harmonic, amp_frac_of_fund_peak, phase_deg)."""
    phi1 = math.acos(pf) * (1 if lag else -1)
    vs, is_ = [], []
    for n in range(N):
        t = n/FS; w = 2*math.pi*freq*t
        v = math.sin(w) + dcv
        for h,a,p in vh: v += a*math.sin(h*w + math.radians(p))
        i = math.sin(w - phi1) + dci
        for h,a,p in ih: i += a*math.sin(h*w + math.radians(p))
        vs.append(v*VPK_V); is_.append(i*IPK_A)
    return vs, is_

def quantise(xs, pk_v, pk_code):
    out=[]
    for x in xs:
        c = int(round(x/pk_v*pk_code))
        out.append(max(-131072, min(131071, c)))
    return out

def rtl_expected(vc, ic):
    p=q=v2=i2=0; vdelay=[0]*QDELAY; d=0; period=0; prev=0; since=0
    for n in range(N):
        vq = vdelay[d]; vdelay[d]=vc[n]; d=(d+1)%QDELAY
        p += vc[n]*ic[n]; q += vq*ic[n]; v2 += vc[n]*vc[n]; i2 += ic[n]*ic[n]
        if prev < 0 and vc[n] >= 0: period = since+1; since=0
        else: since += 1
        prev = vc[n]
    return p,q,v2,i2,i2,period

def physical(vs, is_):
    p = sum(v*i for v,i in zip(vs,is_))/N
    vq = vs[-QDELAY:]+vs[:-QDELAY]
    q = sum(a*b for a,b in zip(vq,is_))/N
    vr = math.sqrt(sum(v*v for v in vs)/N); ir = math.sqrt(sum(i*i for i in is_)/N)
    return p,q,vr,ir

SCEN = [
 # name, freq, pf, lag, v_harm, i_harm, dc_v(frac pk), dc_i(frac pk)
 ("clean_PF0.8",        50.0, 0.8, True,  [], [], 0.0, 0.0),
 ("lowPF0.1_lag",       50.0, 0.1, True,  [], [], 0.0, 0.0),
 ("lowPF0.1_lead",      50.0, 0.1, False, [], [], 0.0, 0.0),
 ("harmonics",          50.0, 0.8, True,
   [(3,0.05,0),(5,0.03,0)], [(3,0.08,30),(5,0.05,-20)], 0.0, 0.0),
 ("dc_offset",          50.0, 0.8, True,  [], [], 0.01, 0.02),
 ("harm_dc_lowPF",      50.0, 0.2, True,
   [(3,0.05,10),(5,0.03,0),(7,0.02,0)],
   [(3,0.10,-15),(5,0.06,25),(7,0.03,0)], 0.01, 0.02),
 ("freq_49.8Hz",        49.8, 0.8, True,  [], [], 0.0, 0.0),
]

def run_rtl(vc, ic, tag):
    hexpath = os.path.join(TBDIR, f"rob_{tag}.hex")
    with open(hexpath,"w") as f:
        for v,i in zip(vc,ic): f.write(f"{v & 0x3FFFF:05x} {i & 0x3FFFF:05x}\n")
    sim = os.path.join(TBDIR, "simrob")
    subprocess.run(["iverilog","-o",sim, os.path.join(TBDIR,"tb_robust.v"),
                    os.path.join(HERE,"rtl","metrology_v3.v")], check=True)
    out = subprocess.run(["vvp",sim,f"+FILE={hexpath}"], cwd=TBDIR, capture_output=True, text=True, check=True).stdout
    m = re.search(r"P=(-?\d+) Q=(-?\d+) V2=(-?\d+) I2=(-?\d+) IN2=(-?\d+) PERIOD=(\d+)", out)
    if not m: raise RuntimeError(f"parse fail {tag}: {out}")
    return tuple(int(x) for x in m.groups())

def pct(a,b): return (a/b-1)*100 if b else float('nan')

print(f"{'scenario':18} {'P_err%':>9} {'Q_rtl%':>9} {'Q_true%':>9} {'Vrms%':>8} {'Irms%':>8} {'P(W)':>9} {'Q(var)':>9} {'per':>4}")
fails=0
for name,freq,pf,lag,vh,ih,dcv,dci in SCEN:
    vs,is_ = waveform(freq,pf,lag,vh,ih,dcv,dci)
    vc = quantise(vs,VPK_V,VPK); ic = quantise(is_,IPK_A,IPK)
    ep,eq,ev2,ei2,ein2,eper = rtl_expected(vc,ic)
    gp,gq,gv2,gi2,gin2,gper = run_rtl(vc,ic,name)
    tp,tq,tvr,tir = physical(vs,is_)
    # RTL sums -> physical
    k = (VPK_V/VPK)*(IPK_A/IPK)
    p_meas = gp*k/N; q_meas = gq*k/N
    vr_meas = math.sqrt(gv2/N)*(VPK_V/VPK); ir_meas = math.sqrt(gi2/N)*(IPK_A/IPK)
    e_p = pct(gp,ep); e_q = pct(gq,eq); e_qt = pct(q_meas,tq)
    e_v = pct(vr_meas,tvr); e_i = pct(ir_meas,tir)
    ok = abs(e_p)<0.02 and abs(e_q)<0.02 and abs(e_v)<0.02 and abs(e_i)<0.02
    if not ok: fails+=1
    print(f"{name:18} {e_p:+9.5f} {e_q:+9.5f} {e_qt:+9.4f} {e_v:+8.5f} {e_i:+8.5f} {p_meas:9.2f} {q_meas:9.2f} {gper:4d} {'OK' if ok else 'FAIL'}")
    if name=="dc_offset":
        ac_p = tp - (dcv*VPK_V)*(dci*IPK_A)
        print(f"  DC detail: P_meas={p_meas:.3f}W, AC-only truth={ac_p:.3f}W, "
              f"DC-power bias={(dcv*VPK_V)*(dci*IPK_A):+.3f}W ({pct(p_meas,ac_p):+.4f}%)")
print("RESULT:", "ALL PASS" if not fails else f"{fails} FAIL")
sys.exit(1 if fails else 0)
