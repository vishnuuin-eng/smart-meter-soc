#!/usr/bin/env python3
"""Generate src/bg094_dac.spice (candidate, param exploration defaults =
base-equivalent) and src/bg094_dac_lb.spice (loop-break diagnostic) from
src/bg091_dac.spice. Params: cgplen XCgp length (40u=2pF base),
rbiaslen A1 bias R (720u base), ainw A1 input finger W (10u x2 base),
rgpdlen split-gp R to DAC segment gates (1u=3k base-ish, 33u~100k),
cmillen Miller cap gp-vr length x25u (1u=50fF base-ish, 40u=2pF)."""
import pathlib, re
M = pathlib.Path(__file__).resolve().parent.parent
src = (M / "src/bg091_dac.spice").read_text()

fix = src.replace(".subckt bg091_dac", ".subckt bg094_dac")
fix = fix.replace("params: rreflen=4514u standw=4.5u",
                  "params: rreflen=4514u standw=4.5u cgplen=160u rbiaslen=720u ainw=10u rgpdlen=1u cmillen=1u rzlen=33u outw=3u")
fix = fix.replace("Xa1 dl vr tail vss nfet_03v3 w=10u l=2u m=2 par=2",
                  "Xa1 dl vr tail vss nfet_03v3 w={ainw} l=2u m=2 par=2")
fix = fix.replace("Xa2 gp vref tail vss nfet_03v3 w=10u l=2u m=2 par=2",
                  "Xa2 gp vref tail vss nfet_03v3 w={ainw} l=2u m=2 par=2")
fix = fix.replace("XRbias vdd nbias vss ppolyf_u_3k r_length=720u r_width=1u",
                  "XRbias vdd nbias vss ppolyf_u_3k r_length={rbiaslen} r_width=1u")
fix = fix.replace("XCgp gp vdd cap_mim_2f0_m3m4_noshield c_length=40u c_width=25u",
                  "Rz gp gpcap {rzlen*3e9}\n"
                  "XCgp gpcap vdd cap_mim_2f0_m3m4_noshield c_length={cgplen} c_width=25u\n"
                  "XCmil gp vr cap_mim_2f0_m3m4_noshield c_length={cmillen} c_width=25u\n"
                  "XRgpd gp gpd vss ppolyf_u_3k r_length={rgpdlen} r_width=1u")
# DAC segment gates gp -> gpd (split-gp RC isolation)
out = []
for line in fix.splitlines():
    if re.match(r"Xpd\d ", line):
        tok = line.split(" "); tok[2] = "gpd"; line = " ".join(tok)
    out.append(line)
fix = "\n".join(out) + "\n"
fix = fix.replace("Xnout yo gn vss vss nfet_03v3 w=3u l=2u m=1 par=1",
                  "Xnout yo gn vss vss nfet_03v3 w={outw} l=2u m=1 par=1")
fix = fix.replace("Xnoutc vref nbc yo yo nfet_03v3 w=3u l=1u m=1 par=1",
                  "Xnoutc vref nbc yo yo nfet_03v3 w={outw} l=1u m=1 par=1")
fix = fix.replace(".ends bg091_dac", ".ends bg094_dac")
hdr = ("* Mission094 const DAC candidate: bg091_dac + compensation params\n"
       "* defaults = chosen compensation: XCgp8pF (cgplen160u) + Rz99k\n"
       "* (rzlen33u, ideal R; ppoly L33u/W1 realization owed), ain W20,\n"
       "* Rgpd3k, Cmil50fF, outw3u. See REPORT sec1.\n"
       "* Production HOLD, schematic only.\n")
(M / "src/bg094_dac.spice").write_text(hdr + fix)

# loop-break: gp -> gpa (amp/XCgp/XCmil/XRgpd input side), gpb = Pref/stand/pnb gates
lb = fix.replace(".subckt bg094_dac vdd vss vref s0 sb0 s1 sb1 s2 sb2 s3 sb3 s4 sb4 s5 sb5 s6 sb6 s7 sb7",
                 ".subckt bg094_dac_lb vdd vss vref s0 sb0 s1 sb1 s2 sb2 s3 sb3 s4 sb4 s5 sb5 s6 sb6 s7 sb7 gpa gpb")
out = []
for line in lb.splitlines():
    if line.startswith("Xa2 "):
        line = line.replace("Xa2 gp", "Xa2 gpa")
    elif line.startswith("Xalp2 "):
        line = line.replace("Xalp2 gp", "Xalp2 gpa")
    elif line.startswith("Rz "):
        line = line.replace("Rz gp", "Rz gpa")
    elif line.startswith("XCmil "):
        line = line.replace("XCmil gp", "XCmil gpa")
    elif line.startswith("XRgpd "):
        line = line.replace("XRgpd gp", "XRgpd gpb")
    elif re.match(r"X(pref|pstand|pnb) ", line):
        tok = line.split(" "); tok[2] = "gpb"; line = " ".join(tok)
    out.append(line)
lb = "\n".join(out) + "\n"
lb = lb.replace(".ends bg094_dac", ".ends bg094_dac_lb")
hdr2 = ("* Mission094 DIAGNOSTIC loop-break const DAC: gp split gpa(amp)/gpb(PMOS gates)\n"
        "* for series voltage-injection AC loop gain. Not a candidate.\n")
(M / "src/bg094_dac_lb.spice").write_text(hdr2 + lb)
print("generated bg094_dac + bg094_dac_lb")

# --- wide-range variant: attenuation 8:1 -> 4:1 (outw 3u->6u default),
# standing recentred standw 4.5u->10.5u/finger (net centre ~-96nA as base).
wide = fix.replace(".subckt bg094_dac", ".subckt bg094_dac_wide")
wide = wide.replace("standw=4.5u", "standw=10.5u").replace("outw=3u", "outw=6u")
wide = wide.replace(".ends bg094_dac", ".ends bg094_dac_wide")
hdr3 = ("* Mission094 wide trim DAC: bg094_dac + attenuation-mirror output\n"
        "* outw param (3u=base 8:1, 4.5u=x1.5 range, 6u=x2 range default),\n"
        "* standw default 10.5u recentres x2 (net centre ~-96nA as base).\n"
        "* Compensation params identical to bg094_dac. Production HOLD.\n")
(M / "src/bg094_dac_wide.spice").write_text(hdr3 + wide)

# --- 9-bit variant for nominal comparison: seg8 256x + s8/sb8 pins,
# standw 10.5u (centre code256 net ~-96nA).
dac9 = fix.replace(".subckt bg094_dac vdd vss vref s0 sb0 s1 sb1 s2 sb2 s3 sb3 s4 sb4 s5 sb5 s6 sb6 s7 sb7",
                   ".subckt bg094_dac9 vdd vss vref s0 sb0 s1 sb1 s2 sb2 s3 sb3 s4 sb4 s5 sb5 s6 sb6 s7 sb7 s8 sb8")
dac9 = dac9.replace("standw=4.5u", "standw=10.5u")
seg8 = ("* seg8 256x (Mission094 9b comparison)\n"
        "Xpd8 d8 gpd vdd vdd pfet_03v3 w=12u l=4u m=32 par=32\n"
        "Xpdc8 c8 gpc d8 d8 pfet_03v3 w=12u l=1u m=32 par=32\n"
        "Xsw8a c8 s8 na vss nfet_03v3 w=16u l=1u m=1 par=1\n"
        "Xsw8b c8 sb8 nb vss nfet_03v3 w=16u l=1u m=1 par=1\n")
dac9 = dac9.replace("* ---- node A attenuation diode", seg8 + "* ---- node A attenuation diode")
dac9 = dac9.replace(".ends bg094_dac", ".ends bg094_dac9")
hdr4 = "* Mission094 9-bit const DAC comparison variant (seg8 added). Production HOLD.\n"
(M / "src/bg094_dac9.spice").write_text(hdr4 + dac9)
print("generated bg094_dac_wide + bg094_dac9")
