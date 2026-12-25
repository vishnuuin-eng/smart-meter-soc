#!/usr/bin/env python3
"""Mission068R slice1 evidence: SRAM macro count/area from pnr/config.yaml,
LEF macro size, die/core/keepout arithmetic, A-vs-B area scenarios,
cache tag-flop cost. All inputs are read from repo files or stated
constants with provenance in SUMMARY.md. Run from project/meter/."""
import re, pathlib
root = pathlib.Path(__file__).resolve().parents[3]  # project/meter
cfg = (root / "pnr/config.yaml").read_text()
inst = re.findall(r'"(u_core\.u_soc\.u_(imem|dmem)\.[^"]+)":\s*\n\s*location: \[(\d+), (\d+)\]', cfg)
imem = [i for i in inst if i[1] == "imem"]; dmem = [i for i in inst if i[1] == "dmem"]
print(f"config.yaml macro instances: total={len(inst)} imem={len(imem)} dmem={len(dmem)}")
print("imem locations:", sorted({(int(x), int(y)) for _, _, x, y in imem}))
print("dmem locations:", sorted({(int(x), int(y)) for _, _, x, y in dmem}))
for key in ["DIE_AREA", "CORE_AREA", "FP_OBSTRUCTIONS"]:
    print(key, re.search(rf"^{key}:.*$", cfg, re.M).group(0))
# LEF size (gf180mcuD PDK in workspace; soc_mem.v header states same)
W, H = 301.300, 515.810
macro = W * H
print(f"\nmacro {W} x {H} um = {macro:.1f} um2 = {macro/1e6:.4f} mm2  [LEF SIZE, measured]")
for n, label in [(20, "A total SRAM (16 imem+4 dmem)"), (16, "A imem 16KB"),
                 (12, "B total SRAM (8 imem+4 dmem)"), (8, "B imem 8KB / saved vs A"),
                 (4, "dmem 4KB")]:
    print(f"  {n:2d} macros {label}: {n*macro:,.0f} um2 = {n*macro/1e6:.3f} mm2")
core = 2540 * 2540; die = 3300 * 3300; keep = 1650 * 200
print(f"\ndie {die:,} um2, core [380,380]-[2920,2920] {core:,} um2, AFE keepout 1650x200={keep:,} um2")
logic = 1_037_000  # claimed ~1.03-1.037 mm2, PNR_RESULTS.md; UNVERIFIED here
print(f"A core occupancy SRAM+logic(claimed)+keepout = {20*macro+logic+keep:,.0f} "
      f"({(20*macro+logic+keep)/core:.1%} of core)")
save = 8 * macro
print(f"\nHalving imem saves 8 macros = {save:,.0f} um2")
print("Parallel AFE deltas vs mux est 272,926 (Mission064/066 estimates):")
for name, afe in [("cap-share parallel", 406926), ("CT parallel", 439926),
                  ("CCIA parallel", 513426), ("baseline parallel", 1273599)]:
    print(f"  {name}: AFE {afe:,} delta {afe-272926:+,} net core saving after SRAM {save-(afe-272926):+,.0f} um2")
print("AFE keepout scenarios (drawn+guard+routing allowance):")
for k in (1_200_000, 1_350_000, 1_500_000):
    print(f"  keepout {k:,}: +{k-keep:,} vs current 330k keepout -> net {save-(k-keep):+,.0f}; "
          f"+{k-272926:,} vs mux est -> net {save-(k-272926):+,.0f} um2")
print("\n4KB direct-mapped XIP cache tag cost (24b flash addr, +1 valid bit;")
print("flop area 43.9 um2 liberty dyn_dfxtp_2 .. 59 um2 PNR_RESULTS dfxtp_2):")
for line in (16, 32, 64, 128, 256):
    lines = 4096 // line
    tagbits = 24 - (line.bit_length() - 1) - (lines.bit_length() - 1) + 1
    flops = lines * tagbits
    print(f"  line {line:3d}B lines {lines:3d} tag {tagbits}b flops {flops:4d} "
          f"area {flops*43.9:,.0f}-{flops*59:,.0f} um2 (excl. controller/mux/decode)")
print("\nSPI fill times (8 bit/B, excl. cmd/addr overhead):")
for nbytes, label in [(32, "cache line 32B"), (128, "cache line 128B"),
                      (1152, "current overlay payload max"), (4096, "4KB overlay slot")]:
    print(f"  {label}: @{1e6:.0f}Hz {nbytes*8/1e6*1e3:.2f} ms, @5MHz {nbytes*8/5e6*1e3:.3f} ms")
print("UART byte time: 9600 baud 8N1 = 1.042 ms/B; 115200 = 86.8 us/B")
