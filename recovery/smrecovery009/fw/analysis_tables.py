#!/usr/bin/env python3
"""SM-RECOVERY-009 memory-feasibility + sensor-mapping tables.

All inputs are project-measured/recorded values, cited in report.md:
 SRAM macro gf180mcu_ocd_ip_sram__sram1024x8m8wm1 301.30x515.81 um
 (rtl/soc_mem.v), logic ~1.03 mm2, AFE nominal 0.396 mm2
 (SM-RECOVERY-008 restatement), die 3.3x3.3, core 2.6x2.6
 (pnr/PNR_RESULTS.md 5an), FW 14718 B, authz+audit host est 838 B.
Sensor scaling assumption from adc/OPTION_A_ENERGY_STUDY.md:
 FS=400 mVpk, 230 Vrms -> 201 mVpk, Imax=6*Ib -> 320 mVpk.
"""
import math

MACRO = 301.30 * 515.81 / 1e6      # mm2 per 1 KiB macro
LOGIC, AFE = 1.03, 0.396
DIE, CORE = 3.3 * 3.3, 2.6 * 2.6
FW, AUTHZ = 14718, 838

print(f"macro area = {MACRO:.4f} mm2/KiB")
print("\n| imem | macros | imem mm2 | SRAM total(+4K dmem) | +logic+AFE | %core 2.6^2 | %die 3.3^2 |")
for kib in (16, 24, 32):
    imem = kib * MACRO
    sram = imem + 4 * MACRO
    tot = sram + LOGIC + AFE
    print(f"| {kib} KiB | {kib} | {imem:.3f} | {sram:.3f} | {tot:.3f} | "
          f"{100*tot/CORE:.1f}% | {100*tot/DIE:.1f}% |")

print("\nFW fit (10% reserve gate: image <= 90% of imem):")
for kib in (16, 24, 32):
    cap = kib * 1024
    gate = int(cap * 0.9)
    for label, size in (("FW now", FW), ("FW+authz838", FW + AUTHZ)):
        print(f" {kib}KiB {label}: {size} B reserve {cap-size} B "
              f"({100*(cap-size)/cap:.1f}%) gate-max {gate} B "
              f"margin-to-gate {gate-size:+d} B")

print("\nDie side needed if core occupancy held at 63% (today's 16K point,")
print("pad ring 0.35 mm/side):")
for kib in (16, 24, 32):
    tot = (kib + 4) * MACRO + LOGIC + AFE
    core_side = math.sqrt(tot / 0.63)
    print(f" {kib}KiB: occupied {tot:.3f} mm2 core {core_side:.2f} mm "
          f"die {core_side+0.7:.2f} mm area {(core_side+0.7)**2:.2f} mm2 "
          f"({100*((core_side+0.7)**2/DIE-1):+.0f}% vs 3.3mm)")

print("\nSensor mapping, 230 V 10(60) A: Ib=10 A, Imax=60 A -> 320 mVpk")
print("sensitivity = 5.333 mVpk per Arms; V: 201 mVpk/230 Vrms")
print("| point | Arms | I mVpk | %FS(400) | P@PF1 W | P@PF0.5 W | P@PF0.1 W |")
for label, a in [("0.002Ib", .02), ("0.004Ib start", .04), ("0.01Ib", .1),
                 ("0.05Ib", .5), ("0.1Ib", 1), ("0.375Ib (=20mVpk)", 3.75),
                 ("Ib", 10), ("2Ib", 20), ("Imax 6Ib", 60)]:
    mv = a * 320 / 60
    print(f"| {label} | {a:g} | {mv:.3f} | {100*mv/400:.2f}% | "
          f"{230*a:g} | {115*a:g} | {23*a:g} |")
print(f"V channel: 0.8Un={201*.8:.0f} mVpk, Un=201, 1.15Un={201*1.15:.0f} "
      f"({100*201*1.15/400:.0f}% FS); I clip at {60*400/320:.0f} Arms sine")
print(f"20 mVpk SNDR point = {20/(320/60):.2f} Arms = 0.375 Ib; "
      f"85 dB there needs noise <= {20/math.sqrt(2)/10**(85/20)*1e3:.3f} uVrms in 500 Hz")
print(f"201 mVpk: 85 dB needs noise <= {201/math.sqrt(2)/10**(85/20)*1e3:.2f} uVrms")

print("\nPhase sensitivity dP/P = tan(phi)*dphi, % per 0.01 deg / per 1 us@50Hz:")
for pf in (1.0, 0.8, 0.5, 0.1):
    tan = math.tan(math.acos(pf)) if pf < 1 else 0.0
    print(f" PF{pf}: {100*tan*math.radians(0.01):.3f}%/0.01deg, "
          f"{100*tan*2*math.pi*50*1e-6:.3f}%/us")

print("\nR-EN budget (OPTION_A part2): worst-sum 0.387%, RSS 0.235% vs 0.5%")
items = [("ADC chain", .013), ("bandgap TC", .203), ("phase resid 0.02deg", .060),
         ("sensor gain drift (assumed)", .100), ("freq", .006),
         ("harmonics", .004), ("DC-in-AC", .001)]
print(" check sum", round(sum(v for _, v in items), 3),
      "rss", round(math.sqrt(sum(v*v for _, v in items)), 3))
