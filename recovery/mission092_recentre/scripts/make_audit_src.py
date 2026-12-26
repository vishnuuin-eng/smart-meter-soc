#!/usr/bin/env python3
"""Generate bg092_audit / bg092_dac_audit from Mission091 sources by
inserting 0 V sense sources only (plus servo voff injection source,
default 0). No device size/topology change. Asserts every replacement."""
import pathlib
M = pathlib.Path(__file__).resolve().parent.parent
REC = M.parent
core = (REC / "mission091_bg_por/src/bg091.spice").read_text()
dac = (REC / "mission091_bg_por/src/bg091_dac.spice").read_text()

def rep(s, old, new):
    assert old in s, old
    assert s.count(old) == 1, (old, s.count(old))
    return s.replace(old, new)

core = rep(core, ".subckt bg091 vdd vss vref ibp ibn icp1 icn2\n+ params: r1len=57u r2len=578u",
           ".subckt bg092_audit vdd vss vref ibp ibn icp1 icn2\n+ params: r1len=57u r2len=578u voff=0")
# PMOS mirror branch drains
for n, node in [(1, "nt1"), (2, "nt2"), (3, "vref"), (6, "nn"), (7, "ibn"), (8, "icn2"), (9, "nb")]:
    old = [l for l in core.splitlines() if l.startswith(f"Xmc{n} ")][0]
    new = old.replace(f"Xmc{n} {node} ", f"Xmc{n} {node}b{n} ", 1)
    core = rep(core, old, new + f"\nVs_b{n} {node}b{n} {node} 0")
# BJTs: split c/b/e with senses. i(Vs_q*c)=Ic, i(Vs_q*b)=Ib, i(Vs_q*e)=Ie
core = rep(core, "Xq1 vss vss nt1 pnp_05p00x05p00",
           "Xq1 c1 b1 nt1q pnp_05p00x05p00\nVs_q1c c1 0 0\nVs_q1b b1 0 0\nVs_q1e nt1 nt1q 0")
for x in "abcdefgh":
    core = rep(core, f"Xq2{x} vss vss e2 pnp_05p00x05p00", f"Xq2{x} c2 b2 e2q pnp_05p00x05p00")
core = rep(core, "Xq2h c2 b2 e2q pnp_05p00x05p00",
           "Xq2h c2 b2 e2q pnp_05p00x05p00\nVs_q2c c2 0 0\nVs_q2b b2 0 0\nVs_q2e e2 e2q 0")
core = rep(core, "Xq3 vss vss e3 pnp_05p00x05p00",
           "Xq3 c3 b3 e3q pnp_05p00x05p00\nVs_q3c c3 0 0\nVs_q3b b3 0 0\nVs_q3e e3 e3q 0")
# resistors / seed2
core = rep(core, "XR1 nt2 e2 vdd ppolyf_u r_length={r1len} r_width=2u",
           "XR1 nt2 e2r vdd ppolyf_u r_length={r1len} r_width=2u\nVs_r1 e2r e2 0")
core = rep(core, "XR2 vref e3 vdd ppolyf_u r_length={r2len} r_width=2u",
           "XR2 vref e3r vdd ppolyf_u r_length={r2len} r_width=2u\nVs_r2 e3r e3 0")
core = rep(core, "XRseed2 vref nt1 vss ppolyf_u_3k r_length={seed2len} r_width=1u",
           "XRseed2 vref nt1s vss ppolyf_u_3k r_length={seed2len} r_width=1u\nVs_seed2 nt1s nt1 0")
# servo
core = rep(core, "Xstail stt pg vdd vdd pfet_03v3 w=7u l=2u m=4 par=4",
           "Xstail sttx pg vdd vdd pfet_03v3 w=7u l=2u m=4 par=4\nVs_stail sttx stt 0")
core = rep(core, "Xsin1 snd1 nt2 stt stt pfet_03v3 w=10u l=4u m=16 par=16",
           "Xsin1 snd1x nt2 stt stt pfet_03v3 w=10u l=4u m=16 par=16\nVs_sin1 snd1x snd1 0")
core = rep(core, "Xsin2 snd2 nt1 stt stt pfet_03v3 w=10u l=4u m=16 par=16",
           "Xsin2 snd2x nt1off stt stt pfet_03v3 w=10u l=4u m=16 par=16\nVs_sin2 snd2x snd2 0\nVoff nt1off nt1 {voff}")
core = rep(core, "Xsfd1 snd1 nn vss vss nfet_03v3 w=5u l=8u m=8 par=8",
           "Xsfd1 snd1 nn sfd1s sfd1s nfet_03v3 w=5u l=8u m=8 par=8\nVs_sfd1 sfd1s 0 0")
core = rep(core, "Xsfd2 snd2 nn vss vss nfet_03v3 w=5u l=8u m=8 par=8",
           "Xsfd2 snd2 nn sfd2s sfd2s nfet_03v3 w=5u l=8u m=8 par=8\nVs_sfd2 sfd2s 0 0")
core = rep(core, "Xsnc1 sna nb snd1 snd1 nfet_03v3 w=7u l=8u m=4 par=4",
           "Xsnc1 snax nb snd1 snd1 nfet_03v3 w=7u l=8u m=4 par=4\nVs_snc1 sna snax 0")
core = rep(core, "Xsnc2 pgd nb snd2 snd2 nfet_03v3 w=7u l=8u m=4 par=4",
           "Xsnc2 pgdx nb snd2 snd2 nfet_03v3 w=7u l=8u m=4 par=4\nVs_snc2 pgd pgdx 0")
core = rep(core, "Xoutd pg pg pgd pgd nfet_03v3 w={diodw} l=1u m=1 par=1",
           "Xoutd pgx pg pgd pgd nfet_03v3 w={diodw} l=1u m=1 par=1\nVs_outd pg pgx 0")
core = rep(core, "Xspc1 sna sna snb snb pfet_03v3 w=10u l=2u m=16 par=16",
           "Xspc1 snax2 sna snb snb pfet_03v3 w=10u l=2u m=16 par=16\nVs_spc1 snax2 sna 0")
core = rep(core, "Xspc2 pg sna sno sno pfet_03v3 w=10u l=2u m=16 par=16",
           "Xspc2 pgx2 sna sno sno pfet_03v3 w=10u l=2u m=16 par=16\nVs_spc2 pgx2 pg 0")
# startup / clamp / seeds into pg,nt1,nt2,vref
core = rep(core, "Xsup st vss vdd vdd pfet_03v3 w=0.5u l=20u m=1 par=1",
           "Xsup stsup vss vdd vdd pfet_03v3 w=0.5u l=20u m=1 par=1\nVs_sup stsup st 0")
core = rep(core, "XRddet ddet vss vss ppolyf_u_3k r_length={rdetlen} r_width=1u",
           "XRddet ddetr vss vss ppolyf_u_3k r_length={rdetlen} r_width=1u\nVs_det ddet ddetr 0")
core = rep(core, "Xseedd pg pg seedm seedm nfet_03v3 w={diodw} l=1u m=1 par=1",
           "Xseedd pgse pg seedm seedm nfet_03v3 w={diodw} l=1u m=1 par=1\nVs_seedd pg pgse 0")
for nm, node in [("A", "nt1"), ("B", "nt2"), ("C", "vref")]:
    old = [l for l in core.splitlines() if l.startswith(f"Xseed{nm} ")][0]
    core = rep(core, old, old.replace(f"Xseed{nm} {node} ", f"Xseed{nm} {node}s{nm} ", 1)
               + f"\nVs_seed{nm} {node}s{nm} {node} 0")
core = rep(core, "Xclamp2 pg pg clm clm pfet_03v3 w={clampw} l=1u m=1 par=1",
           "Xclamp2 pgcl pg clm clm pfet_03v3 w={clampw} l=1u m=1 par=1\nVs_clamp pgcl pg 0")
core = core.replace(".ends bg091", ".ends bg092_audit")
core = "* Mission092 audit copy of bg091: 0V sense sources only + voff\n" + core
(M / "src/bg092_audit.spice").write_text(core)

dac = rep(dac, ".subckt bg091_dac ", ".subckt bg092_dac_audit ")
dac = rep(dac, "Xprec vr gpc prd prd pfet_03v3 w=6u l=1u m=2 par=2",
          "Xprec vrr gpc prd prd pfet_03v3 w=6u l=1u m=2 par=2\nVs_pref vrr vr 0")
dac = rep(dac, "Xpstandc vref gpc std std pfet_03v3 w=6u l=1u m=1 par=1",
          "Xpstandc vrefst gpc std std pfet_03v3 w=6u l=1u m=1 par=1\nVs_stand vrefst vref 0")
dac = rep(dac, "Xnoutc vref nbc yo yo nfet_03v3 w=3u l=1u m=1 par=1",
          "Xnoutc vrefsk nbc yo yo nfet_03v3 w=3u l=1u m=1 par=1\nVs_sink vref vrefsk 0")
dac = dac.replace(".ends bg091_dac", ".ends bg092_dac_audit")
dac = "* Mission092 audit copy of bg091_dac: 0V sense sources only\n" + dac
(M / "src/bg092_dac_audit.spice").write_text(dac)
print("AUDIT_SRC_OK", len(core), len(dac))
