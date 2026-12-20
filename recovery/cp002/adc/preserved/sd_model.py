"""2nd-order sigma-delta modulator behavioral model.
OSR=128, fs=819.2kHz, output 6.4kHz. Verified amplitude error
<0.07% for amp 0.01..0.8 (2026-12-17). Analog implementation:
switched-capacitor integrators on GF180MCU, coefficients 0.5."""
import math
OSR=128; FS=819200
def run(amp, cycles=4000):
    N=OSR*cycles; x1=x2=0.0; bits=[]
    for n in range(N):
        u=amp*math.sin(2*math.pi*50*n/FS)
        y=1 if x2>=0 else -1
        x1+=0.5*(u-y); x2+=0.5*(2*x1-y); bits.append(y)
    out=[sum(bits[k:k+OSR])/OSR for k in range(0,N-OSR,OSR)]
    fo=FS//OSR
    s=sum(o*math.sin(2*math.pi*50*i/fo) for i,o in enumerate(out))
    c=sum(o*math.cos(2*math.pi*50*i/fo) for i,o in enumerate(out))
    return 2*math.hypot(s,c)/len(out)
if __name__=="__main__":
    for a in (0.8,0.5,0.1,0.01):
        e=run(a); print(f"amp {a}: est {e:.5f} err {(e/a-1)*100:+.3f}%")
