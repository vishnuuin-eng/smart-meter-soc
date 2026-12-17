"""Reference metrology model: single-phase energy measurement.
Synthetic 230V/50Hz, samples at 6400 Hz (128/cycle)."""
import math

FS=6400; F=50; N=FS*2  # 2 seconds
def measure(vrms, irms, pf):
    phi=math.acos(pf); e=0.0; vs=0.0; isq=0.0
    for n in range(N):
        t=n/FS
        v=vrms*math.sqrt(2)*math.sin(2*math.pi*F*t)
        i=irms*math.sqrt(2)*math.sin(2*math.pi*F*t-phi)
        e+=v*i/FS; vs+=v*v; isq+=i*i
    p=e/2; vr=math.sqrt(vs/N); ir=math.sqrt(isq/N)
    return p, vr, ir, p/(vr*ir)
for pf in (1.0,0.8,0.5):
    p,vr,ir,pfm=measure(230,10,pf)
    print(f"PF set {pf}: P={p:.2f}W (expect {2300*pf:.0f}) Vrms={vr:.2f} Irms={ir:.3f} PF={pfm:.4f} err={(p/(2300*pf)-1)*100:+.4f}%")
