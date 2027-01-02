#!/usr/bin/env python3
"""Mission174 structural checker (no EDA tools in VM session).
Checks: 91 analog top pins, analog_if fully connected in
chip_top_iface, missing-source/internal names absent as ports,
cfg decode present, pin CSV = 91 unique, pitch minima."""
import csv, pathlib, re, sys
here = pathlib.Path(__file__).parent
rtl = here / "rtl"
top = (rtl/"chip_top_iface.v").read_text()
aif = (rtl/"analog_if.v").read_text()
soc = (rtl/"soc_full_iface.v").read_text()
fails = []
def chk(cond, msg):
    print(("ok: " if cond else "FAIL: ") + msg)
    if not cond: fails.append(msg)

# analog pin count from top port decls between markers
seg = top.split("from ANALOG170F (8)")[1].split("modulator timing")[0]
pins = 0
for m in re.finditer(r"(?:input|output)\s+wire\s+(?:\[(\d+):0\]\s+)?([a-z_0-9]+(?:\s*,\s*(?:input|output)\s+wire\s+[a-z_0-9]+)*)", seg):
    w = int(m.group(1))+1 if m.group(1) else 1
    names = re.findall(r"[a-z][a-z_0-9]*", m.group(2))
    names = [n for n in names if n not in ("input","output","wire")]
    pins += w * len(names)
chk(pins == 91, f"analog top pins = {pins} (expect 91)")

# every analog_if port connected in instantiation
ports = re.findall(r"^\s+(?:input|output)\s+(?:wire|reg)\s+(?:\[\d+:\d+\]\s+)?([a-z_][a-z_0-9]*)",
                   aif, re.M)
inst = top.split("analog_if u_analog_if")[1].split(");")[0]
missing = [p for p in ports if f".{p}(" not in inst]
chk(not missing, f"analog_if ports {len(ports)}, unconnected {missing}")

for bad in ["clk_v16","por_nt1","bg_ibp","bg_ibn","bg_icp","bg_icn",
            "phi1","vref","vcm","nb_cascn","pb_bias"]:
    chk(not re.search(rf"(input|output)\s+wire\s+(\[\d+:\d+\]\s+)?{bad}\b", seg),
        f"no analog top port for {bad} (missing-source/internal)")
chk("is_analog = is_meter && bus_addr[7]" in soc, "cfg decode 0x4000_0080 present")
chk("is_analog ? cfg_rdata" in soc, "cfg rdata mux present")
chk(".enable(adc_timing_en)" in top, "adc_timing gated by CLK_EN")
chk(top.count(".en(bit_valid_out)") == 6, "CIC+dither en = bit_valid_out (6)")
chk("soc_full_iface" in top and "module soc_full_iface" in soc, "soc_full_iface wired")

rows = list(csv.DictReader(open(here/"pin_placement_91.csv")))
chk(len(rows) == 91 and len({r['pin'] for r in rows}) == 91, "pin CSV 91 unique")
nx = sorted(float(r['x_um']) for r in rows if r['edge']=="north")
ey = sorted(float(r['y_um']) for r in rows if r['edge']=="east_channel")
chk(len(nx)==43 and min(b-a for a,b in zip(nx,nx[1:])) >= 5.6-1e-9,
    f"north 43 pins min pitch {min(b-a for a,b in zip(nx,nx[1:])):.1f} um")
chk(len(ey)==48 and min(b-a for a,b in zip(ey,ey[1:])) >= 14.0-1e-9,
    f"east 48 pins min pitch {min(b-a for a,b in zip(ey,ey[1:])):.1f} um")
print("CHECK_IFACE", "PASS" if not fails else f"FAIL {fails}")
sys.exit(1 if fails else 0)
