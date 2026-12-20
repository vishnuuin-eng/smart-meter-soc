#!/usr/bin/env python3
"""CP003-05 qualification (exact integer models, no RTL change):
- HPF fixed-point (rtl/metrology_v4.v): y += x-x_prev - (y>>>12),
  26-bit state x<<8, output sat18(y>>>8). DC rejection, deadband
  asymmetry, 50 Hz gain/phase, saturation, settling.
- Creep/no-load (rtl/meter_post_serial.v + dlms_model creep flag):
  threshold semantics with LABELLED ENGINEERING test values only
  (no regulatory threshold is asserted; standards limits BLOCKED).
- Long-duration energy arithmetic (fractions): register and
  uint32-presentation rollover times, save-cadence wear/loss.
"""
import math
from fractions import Fraction

def s26(v):
    v &= (1 << 26) - 1
    return v - (1 << 26) if v >> 25 else v

def sat18(s):
    t = s >> 8
    return 131071 if t > 131071 else (-131072 if t < -131072 else t)

class HPF:
    def __init__(self):
        self.xp = 0; self.y = 0
    def step(self, x):
        xv = s26(x << 8)
        self.y = s26(xv - self.xp + self.y - (self.y >> 12))
        self.xp = xv
        return sat18(self.y)

print("== HPF DC rejection / deadband (fs=6.4kHz, alpha=4095/4096)")
for dc in [1000, 100, 10, 1, -1, -10, -100, -1000, 131071, -131072]:
    h = HPF(); out = 0
    for _ in range(64000):          # 10 s
        out = h.step(dc)
    print(f"  DC {dc:+7d} codes -> steady output {out:+d} codes "
          f"(internal y={h.y})")
print("  NOTE asymmetry: y in [0,4095] is a fixed point (y>>>12=0),")
print("  so positive DC leaves up to +15 output codes residual;")
print("  negative DC decays to exactly 0 (y>>>12=-1 for y<0).")
print("  +15/131072 = 0.011% FS offset on each channel; P cross-term")
print("  offset x AC averages ~0 over integer cycles, offset x offset")
print("  is (15/131072)^2 = 1.3e-8 of FS power. Energy impact bounded")
print("  negligible, but the deadband is real and now documented.")

print("== HPF 50 Hz gain/phase (steady state, amplitude 100000)")
h = HPF(); outs = []
for n in range(6400 * 4):
    x = round(100000 * math.sin(2 * math.pi * 50 * n / 6400))
    outs.append(h.step(x))
seg = outs[-1280:]                  # last 10 cycles
# DFT at 50 Hz
re = sum(v * math.cos(2 * math.pi * 50 * i / 6400) for i, v in enumerate(seg))
im = -sum(v * math.sin(2 * math.pi * 50 * i / 6400) for i, v in enumerate(seg))
amp = 2 * math.hypot(re, im) / len(seg)
phase_deg = math.degrees(math.atan2(im, re)) + 90.0
print(f"  gain={amp/100000:.6f} phase={phase_deg:+.4f} deg "
      f"(both channels alike; cancels in P, Q delay bias is in the")
print(f"  3100 urad intrinsic phase cal)")

print("== HPF settling (DC step 10000 codes, output vs time)")
h = HPF()
marks = {128: None, 6400: None, 12800: None, 25600: None}
for n in range(1, 25601):
    o = h.step(10000)
    if n in marks: marks[n] = o
for n, o in marks.items():
    print(f"  t={n/6400:.2f}s output={o} codes")
print("  Firmware discards first 2 s window after reset (main.c),")
print("  consistent with ~3 tau (tau=0.64 s) settling.")

print("== HPF saturation / step wrap (26-bit state)")
for amp in [100000, 131071]:
    h = HPF(); outs = []
    for n in range(6400 * 4):
        x = round(amp * math.sin(2 * math.pi * 50 * n / 6400))
        outs.append(h.step(max(-131072, min(131071, x))))
    seg = outs[-1280:]
    print(f"  sine amp {amp}: output range [{min(seg)}, {max(seg)}]")
print("  x<<8 fits 26-bit signed exactly at FS (max 33554176 < 2^25).")
print("  BUT sample-to-sample difference xv-xv_p is 26-bit: a step")
print("  |dx| >= 131072 codes wraps (e.g. +131071 -> -131071 step")
print("  diff -67108352 mod 2^26 = +512, HPF misses the step and")
print("  decays via the leak term instead). Mains sine at FS amp:")
print(f"  max |dx|/sample = {131071*2*math.pi*50/6400:.0f} codes, "
      f"20x margin; fault transients / mux glitches could violate.")
print("  rtl/metrology_v4.v is outside CP003 stream-B ownership:")
print("  flagged as defect candidate, NOT fixed here. Fix would be")
print("  27-bit state/difference (PPA re-measure required).")

print("== Creep / no-load (ENGINEERING test values, NOT regulatory)")
# meter_post_serial: creep_active = |p_cal| < creep_thresh, p_cal=0
# dlms_model: creep flag zeroes P after rotation, Q unaffected.
sum_per_watt = Fraction(23040000000000, 1840)
for watts in [0, 1, 5, 10]:
    print(f"  {watts} W window sum = {float(sum_per_watt*watts):.4e} "
          f"code^2*samples")
print("  thresh=0 (default, no cal record): |p|<0 never true, creep")
print("  suppression DISABLED -- no-load energy registers as measured")
print("  (defined behaviour; a product creep threshold must come")
print("  from the licensed standard / product definition, BLOCKED).")
print("  thresh=6.26e10 (~5 W engineering example): windows below")
print("  ~5 W zero P and set creep flag; Q still accumulates")
print("  (existing semantics, verified in cp003_energy_test).")
print("  No-load with HPF residual: V/I offsets <=15 codes each ->")
print(f"  spurious P sum <= 12800*15*15 = {12800*225} = "
      f"{float(Fraction(12800*225,1)/sum_per_watt):.2e} W equivalent,")
print("  far below any plausible creep threshold; ADC offset/noise")
print("  (not HPF deadband) dominates real no-load behaviour and is")
print("  an analog-characterisation item, not qualified here.")

print("== Long-duration energy arithmetic (exact fractions)")
delta = Fraction(23040000000000 >> 8) * 81843   # per 1840W window
unit = Fraction(1 << 56)
per_window = delta / unit                       # centi-kWh
print(f"  1840 W: {float(per_window):.8f} centi-kWh / 2 s window")
for years in [1, 10, 30]:
    windows = Fraction(years * 36525, 100) * 86400 / 2
    centi = per_window * windows
    print(f"  {years:2d} yr continuous 1840 W: {float(centi)/100:,.1f} kWh, "
          f"register={int(centi)} centi-kWh (int64 headroom "
          f"{float(Fraction(2**63-1,1)/centi):.2e}x)")
for watts in [1840, 18400, 100000]:
    # uint32 presentation wrap: 2^32 centi-kWh
    years = Fraction(2**32, 100) / (Fraction(watts, 1000) * 8766)
    print(f"  uint32 DLMS/profile presentation wraps after "
          f"{float(years):,.1f} yr at {watts} W continuous "
          f"(internal int64 saturates, never wraps)")
print("  Remainder invariant bounds accumulator < 2^56 forever;")
print("  36M-window sanitizer run (~2.3 yr mixed sign) is exact vs")
print("  __int128 reference (cp003_energy_test).")

print("== Save cadence wear / loss (60 windows = 120 s, dirty only)")
print("  42 records/sector, 2 sectors alternate: erase at most every")
print("  42*120 s = 84 min under continuous whole-unit increments.")
for cycles in [10000, 100000]:
    years = cycles * 84 * 60 / (365.25 * 86400)
    print(f"  NOR {cycles} erase cycles/sector -> {years:.1f} yr at "
          f"max cadence (part endurance unverified: product decision)")
for watts in [1840, 18400]:
    print(f"  power-fail loss bound at {watts} W: 120 s = "
          f"{watts*120/3.6e6:.3f} kWh + torn-record fallback (<=1 cadence)")
print("  Hardware power-fail save trigger (holdup energy) would cut")
print("  both wear and loss; not present in this design -- flagged.")
print("CP003 QUALIFY DONE")
