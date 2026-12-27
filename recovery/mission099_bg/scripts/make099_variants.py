#!/usr/bin/env python3
"""Generate Mission099 core variants from verbatim bg092_cand.spice
(md5 1805120bcc52c6aff24a9054a9d6194e, checked in REPORT):
- bg099_hys: + Xhys NMOS st->vss gated by stb (started flag): once
  started (stb high) it helps hold st low, so vref must fall further
  to re-trigger seed than it rose to release (Schmitt). hysrlen param (w0.5/L40 + ppoly degeneration; L binning max ~50u). NOTE first attempt XRfb st->ddet resistor REJECTED by
  measurement 099: it loads st, lowers trip and destroys hysteresis
  (31mV->2mV tt27), rfb250u prevents arming.
- bg099_chop: + clk/clkb ports and 8 NMOS chop switches (chopw param,
  default 1u per Mission092 recipe) cross-swapping servo input pair
  gates and input/fold drains, topology as Mission091 bg091_chop but
  on the bg092_cand core (throttle/arm-seed/Cnb retained).
Schematic only, layout gated, no push, production HOLD."""
import pathlib
M = pathlib.Path(__file__).resolve().parent.parent
base = (M / "src/bg092_cand.spice").read_text()

# ---- hysteresis variant ----
h = base.replace(".subckt bg092_cand vdd vss vref ibp ibn icp1 icn2",
                 ".subckt bg099_hys vdd vss vref ibp ibn icp1 icn2")
assert h != base
h = h.replace("+ seedw=0.5u seedl=8u",
              "+ seedw=0.5u seedl=8u hysrlen=1000u")
old = "XRddet ddet vss vss ppolyf_u_3k r_length={rdetlen} r_width=1u\n"
assert old in h
h = h.replace(old, old +
              "* Mission099 hysteresis: stb-gated NMOS pulldown holds st low once started\n"
              "Xhys st stb hysn vss nfet_03v3 w=0.5u l=40u m=1 par=1\n"
              "XRhys hysn vss vss ppolyf_u_3k r_length={hysrlen} r_width=1u\n")
h = h.replace(".ends bg092_cand", ".ends bg099_hys")
h = ("* Mission099 bg099_hys: bg092_cand + detector hysteresis Xhys\n"
     "* stb-gated NMOS pulldown on st (w0.5/L40 + XRhys hysrlen param).\n" + h)
(M / "src/bg099_hys.spice").write_text(h)

# ---- chopped variant ----
c = base.replace(".subckt bg092_cand vdd vss vref ibp ibn icp1 icn2",
                 ".subckt bg099_chop vdd vss vref ibp ibn icp1 icn2 clk clkb")
assert c != base
c = c.replace("+ seedw=0.5u seedl=8u",
              "+ seedw=0.5u seedl=8u chopw=1u")
subs = [
 ("Xsin1 snd1 nt2 stt stt", "Xsin1 a1 g1 stt stt"),
 ("Xsin2 snd2 nt1 stt stt", "Xsin2 a2 g2 stt stt"),
 ("Xsfd1 snd1 nn vss vss", "Xsfd1 fd1 nn vss vss"),
 ("Xsfd2 snd2 nn vss vss", "Xsfd2 fd2 nn vss vss"),
 ("Xsnc1 sna nb snd1 snd1", "Xsnc1 sna nb fd1 fd1"),
 ("Xsnc2 pgd nb snd2 snd2", "Xsnc2 pgd nb fd2 fd2"),
]
for a, b in subs:
    assert a in c, a
    c = c.replace(a, b)
sw = ("* Mission099 chop cross switches NMOS W=chopw L1 (input + drain)\n"
      "Xswi1 nt2 clk g1 vss nfet_03v3 w={chopw} l=1u m=1 par=1\n"
      "Xswi2 nt1 clk g2 vss nfet_03v3 w={chopw} l=1u m=1 par=1\n"
      "Xswi3 nt2 clkb g2 vss nfet_03v3 w={chopw} l=1u m=1 par=1\n"
      "Xswi4 nt1 clkb g1 vss nfet_03v3 w={chopw} l=1u m=1 par=1\n"
      "Xswd1 a1 clk fd1 vss nfet_03v3 w={chopw} l=1u m=1 par=1\n"
      "Xswd2 a2 clk fd2 vss nfet_03v3 w={chopw} l=1u m=1 par=1\n"
      "Xswd3 a1 clkb fd2 vss nfet_03v3 w={chopw} l=1u m=1 par=1\n"
      "Xswd4 a2 clkb fd1 vss nfet_03v3 w={chopw} l=1u m=1 par=1\n")
c = c.replace(".ends bg092_cand", sw + ".ends bg099_chop")
c = ("* Mission099 bg099_chop: bg092_cand + servo chopping (091 topology,\n"
     "* chopw default 1u per Mission092 recipe). Static clk=3.3/clkb=0 =\n"
     "* phase A (unchopped-equivalent small signal + switch Ron).\n" + c)
(M / "src/bg099_chop.spice").write_text(c)
print("VARIANTS_DONE")
