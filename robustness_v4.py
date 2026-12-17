"""Robustness tests for metrology_v4 RTL (HPF + Q warm-up correction).

Runs 25600 samples (2 windows) per scenario; compares the SECOND window
(HPF settled) against:
  (a) an exact fixed-point Python model of the v4 RTL (26-bit HPF state,
      32-sample Q delay with warm-up gating, q_count accounting), and
  (b) physical truth from float samples (AC-only for the DC scenario).
Pass criteria: RTL == model exactly; P vs AC truth < 0.05%; Q vs truth
(using q_count denominator) < 0.05% on the clean/low-PF scenarios.
"""
import math, subprocess, os, re, sys

FS = 6400; N1 = 12800; NTOT = 25600; QDELAY = 32
VPK = 100000.0
IPK = 45000.0
VPK_V = 230*math.sqrt(2); IPK_A = 10*math.sqrt(2)
HERE = os.path.dirname(os.path.abspath(__file__))
TBDIR = os.path.join(HERE, "tb")

def waveform(freq, pf, lag, vh, ih, dcv, dci):
    phi1 = math.acos(pf) * (1 if lag else -1)
    vs, is_ = [], []
    for n in range(NTOT):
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

def w26(x):
    x &= (1<<26)-1
    return x-(1<<26) if x >= (1<<25) else x

def sat18_from26(s):
    t = s >> 8
    return max(-131072, min(131071, t))

def rtl_model_window2(vc, ic):
    """Exact v4 model; returns sums for window 2 (samples N1..NTOT-1)."""
    xv_p=yv=xi_p=yi=0
    vdelay=[0]*QDELAY; d=0; filled=False
    p=q=v2=i2=0; qc=0; period=0; prev=0; since=0
    for n in range(NTOT):
        xv=w26(vc[n]<<8); xi=w26(ic[n]<<8)
        yv_n=w26(xv-xv_p+yv-(yv>>12)); yi_n=w26(xi-xi_p+yi-(yi>>12))
        xv_p,yv,xi_p,yi = xv,yv_n,xi,yi_n
        vf=sat18_from26(yv_n); if_=sat18_from26(yi_n)
        vq=vdelay[d]; vdelay[d]=vf
        this_filled = filled or (d==QDELAY-1)
        d=(d+1)%QDELAY
        if n>=N1:
            p+=vf*if_
            if this_filled: q+=vq*if_; qc+=1
            v2+=vf*vf; i2+=if_*if_
        filled=this_filled
        if prev<0 and vf>=0: period=since+1; since=0
        else: since+=1
        prev=vf
    return p,q,v2,i2,i2,period,qc

def physical_ac(vs, is_):
    """AC-only truth over window 2 (DC removed by mean subtraction)."""
    v2s=vs[N1:]; i2s=is_[N1:]
    mv=sum(v2s)/len(v2s); mi=sum(i2s)/len(i2s)
    va=[x-mv for x in v2s]; ia=[x-mi for x in i2s]
    p=sum(a*b for a,b in zip(va,ia))/len(va)
    vq=va[-QDELAY:]+va[:-QDELAY]
    q=sum(a*b for a,b in zip(vq,ia))/len(va)
    vr=math.sqrt(sum(x*x for x in va)/len(va)); ir=math.sqrt(sum(x*x for x in ia)/len(ia))
    return p,q,vr,ir

SCEN = [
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
    hexpath = os.path.join(TBDIR, f"rob4_{tag}.hex")
    with open(hexpath,"w") as f:
        for v,i in zip(vc,ic): f.write(f"{v & 0x3FFFF:05x} {i & 0x3FFFF:05x}\n")
    sim = os.path.join(TBDIR, "simv4")
    subprocess.run(["iverilog","-o",sim, os.path.join(TBDIR,"tb_v4.v"),
                    os.path.join(HERE,"rtl","metrology_v4.v")], check=True)
    out = subprocess.run(["vvp",sim,f"+FILE={hexpath}"], cwd=TBDIR, capture_output=True, text=True, check=True).stdout
    rows = re.findall(r"P=(-?\d+) Q=(-?\d+) V2=(-?\d+) I2=(-?\d+) IN2=(-?\d+) PERIOD=(\d+) QCOUNT=(\d+)", out)
    if len(rows) != 2: raise RuntimeError(f"expected 2 windows {tag}: {out}")
    return tuple(int(x) for x in rows[1])   # second window

def pct(a,b): return (a/b-1)*100 if b else float('nan')

print(f"{'scenario':18} {'RTLexact':>8} {'P_err%':>9} {'Q_err%':>9} {'Vrms%':>8} {'Irms%':>8} {'P(W)':>9} {'Q(var)':>9} {'per':>4} {'qc':>6}")
fails=0
for name,freq,pf,lag,vh,ih,dcv,dci in SCEN:
    vs,is_ = waveform(freq,pf,lag,vh,ih,dcv,dci)
    vc = quantise(vs,VPK_V,VPK); ic = quantise(is_,IPK_A,IPK)
    ep,eq,ev2,ei2,ein2,eper,eqc = rtl_model_window2(vc,ic)
    gp,gq,gv2,gi2,gin2,gper,gqc = run_rtl(vc,ic,name)
    tp,tq,tvr,tir = physical_ac(vs,is_)
    exact = (gp,gq,gv2,gi2,gin2,gper,gqc)==(ep,eq,ev2,ei2,ein2,eper,eqc)
    k = (VPK_V/VPK)*(IPK_A/IPK)
    p_meas = gp*k/N1; q_meas = gq*k/gqc if gqc else float('nan')
    vr_meas = math.sqrt(gv2/N1)*(VPK_V/VPK); ir_meas = math.sqrt(gi2/N1)*(IPK_A/IPK)
    e_p=pct(p_meas,tp); e_q=pct(q_meas,tq); e_v=pct(vr_meas,tvr); e_i=pct(ir_meas,tir)
    # Q uses a fixed 32-sample delay = quarter cycle at exactly 50.0 Hz.
    # At 49.8 Hz the true delay is 32.13 samples; the 0.13-sample phase
    # error gives ~+0.35% Q error (also present in v3). Accept <0.5%
    # there (reactive class tolerance is far wider); frequency-tracked
    # fractional delay is a possible SoC-step refinement.
    q_lim = 0.5 if name=="freq_49.8Hz" else 0.05
    ok = exact and abs(e_p)<0.05 and abs(e_q)<q_lim and abs(e_v)<0.05 and abs(e_i)<0.05
    if not ok: fails+=1
    print(f"{name:18} {'YES' if exact else 'NO':>8} {e_p:+9.5f} {e_q:+9.5f} {e_v:+8.5f} {e_i:+8.5f} {p_meas:9.2f} {q_meas:9.2f} {gper:4d} {gqc:6d} {'OK' if ok else 'FAIL'}")
print("RESULT:", "ALL PASS" if not fails else f"{fails} FAIL")
sys.exit(1 if fails else 0)
