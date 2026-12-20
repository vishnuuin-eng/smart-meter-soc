#!/usr/bin/env python3
"""CP004 metrology model: exact integer HPF (old vs CP004),
energy scale fraction, NOR wear/page analysis, RAM options.
No regulatory threshold is asserted anywhere here."""
import cmath, math
from fractions import Fraction

def hpf(samples, new=True):
    xp = y = 0
    out = []
    for x in samples:
        xs = x << 8
        if new:
            leak = (y >> 12) + (1 if (y > 0 and y & 0xFFF) else 0)
            t = xs - xp + y - leak
            y = max(-33554432, min(33554431, t))
        else:
            y = ((xs - xp + y - (y >> 12) + (1 << 25)) % (1 << 26)) - (1 << 25)
        xp = xs
        out.append(max(-131072, min(131071, y >> 8)))
    return out

def sine_gain_phase(freq, amp=100000, n=128000):
    s = [round(amp * math.sin(2 * math.pi * freq * k / 6400))
         for k in range(n)]
    o = hpf(s)[n // 2:]
    # DFT at freq over the settled half
    acc = sum(v * cmath.exp(-2j * math.pi * freq * k / 6400)
              for k, v in enumerate(o))
    ref = sum(v * cmath.exp(-2j * math.pi * freq * k / 6400)
              for k, v in enumerate(s[n // 2:]))
    g = acc / ref
    return abs(g), math.degrees(cmath.phase(g))

print("== HPF exact integer model")
for dc in (15, 1000, -1000):
    print(f"DC {dc:+d}: old residual {hpf([dc]*30000, False)[-1]} "
          f"new residual {hpf([dc]*30000)[-1]} codes")
seq = [-131072] * 30000 + [131071]
print(f"step -FS->+FS: old {hpf(seq, False)[-1]} new {hpf(seq)[-1]}")
for f in (47.5, 50.0, 52.5, 150.0, 250.0):
    g, ph = sine_gain_phase(f)
    print(f"f={f:6.1f} Hz gain {g:.6f} phase {ph:+.4f} deg "
          f"(both channels alike, cancels in P to first order)")
# DC offset spurious power: V/I offsets 100 codes each, old HPF
# residual 15 codes both -> P offset 15*15*N sum units
spurious_w = 15 * 15 * 12800 / 2.88e13 * 2300
print(f"old HPF DC-residual spurious P (15x15 codes): "
      f"{spurious_w:.2e} W; new HPF: 0 (exact DC decay)")

print("\n== Energy scale (exact fraction)")
# sum -> ckWh: P = sum/N/(Vcpv*Icpa), Vcpv=100000/(230*sqrt2),
# Icpa=45000/(10*sqrt2); Vcpv*Icpa = 4.5e9/(2300) exactly? 
# (100000*45000)/(230*10*2) = 4.5e9/4600
prod = Fraction(100000 * 45000, 4600)
k = Fraction(2, 12800) / prod / 3600000 * 100  # ckWh per sum unit
print(f"Vcpv*Icpa = {float(prod):.4f} codes^2/W")
print(f"k = {float(k):.6e} ckWh/sum-unit")
k_q64 = k * (1 << 64)
print(f"K_Q64 exact {float(k_q64):.3f}, firmware 81843, "
      f"rel err {abs(81843/float(k_q64)-1)*100:.5f}%")
print(">>8 pre-shift truncation: <=255 sum-units/window lost "
      "in (sum>>8); at 2.3 W sum=2.88e10 rel <= 8.9e-9")

print("\n== NOR wear / page analysis (hardware-unverified)")
print("record 96 B, slots/sector 42, page-crossing slots:",
      [s for s in range(42) if (s * 96) % 256 + 96 > 256])
print("spi_flash program splits at 256 B pages; commit byte "
      "is a separate 1 B program (code-inspected)")
for cadence_s in (120,):
    erase_h = cadence_s * 84 / 3600
    for cycles in (10000, 100000):
        print(f"save every {cadence_s}s dirty: erase every "
              f"{erase_h:.1f} h/sector-pair, {cycles} cycles -> "
              f"{erase_h * cycles / 24 / 365:.1f} yr")
print("profile flash: 128 sectors x 170 rec, erase/sector/cycle, "
      "21760 entries = 453 d @30min before overwrite")
print("partitions: profile 0x040000-0x0C0000, sec 0x0C0000-"
      "0x0C4000, overlay 0x0C4000-0x0CA000, meter-state "
      "0x0CA000-0x0CC000, sec overlay 0x0CC000-0x0CC800, "
      "event/billing above 0x0CD000 (reserved, unimplemented)")

print("\n== RAM expansion options (only if stack gate had failed; "
      "it passes, see report)")
print("dmem +1 KB = +4x sram1024x8 macros = +0.622 mm2 "
      "(301.30x515.81 um each, soc_mem.v), die 3.3x3.3 mm "
      "-> area +5.7% of die; sync-read wait state unchanged; "
      "PDN/routing rework in east strip (D-02 area) -- "
      "labelled estimate, not measured")
print("chosen instead: profile ring 64->48 (-256 B BSS), "
      "drbg_rk 176->16 HW (-160 B), overlay window "
      "1024->1152 (+128 B), boot outline, rk stack 176->16")
