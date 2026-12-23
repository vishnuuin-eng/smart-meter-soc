"""MISSION013 architecture batches (imported by run013.py).
Sign convention from diagnosis: +charge injected into n1 drives out DOWN
(sv step +40mV -> out -10mV, 012); drift out UP = -5.11fC/cycle into n1
equiv, compensation = +524pA continuous or +5.11fC/cycle into n1."""

def packet_pwl(vdd=3.3, tstop_us=60, T=9.765625):
    """SC charge packet once/chop cycle: Ccomp=31fF charged to
    vhi=vcm+165mV (phi_a, 0.2-2.2us into cycle), discharged into n1
    (phi_b, 2.4-4.4us). Q=31fF*165mV=5.115fC/cycle into n1."""
    pa, pb = [(0, 0)], [(0, 0)]
    k = 0
    while k * T < tstop_us:
        t0 = k * T
        pa += [(t0 + 0.2, 0), (t0 + 0.22, vdd), (t0 + 2.2, vdd), (t0 + 2.22, 0)]
        pb += [(t0 + 2.4, 0), (t0 + 2.42, vdd), (t0 + 4.4, vdd), (t0 + 4.42, 0)]
        k += 1
    f = lambda p: "PWL(" + " ".join(f"{a:.4f}u {b}" for a, b in p) + ")"
    return (f"Vphia phia 0 {f(pa)}\nVphib phib 0 {f(pb)}\n"
            "Vvhi vhi 0 1.815\n"
            ".model swpkt sw(vt=0.5 vh=0.05 ron=100 roff=1e12)\n"
            "Spkta vhi ctop phia 0 swpkt\nSpktb n1 ctop phib 0 swpkt\n"
            "Ccomp ctop vcm 31f\n")

def sc_phases(vdd=3.3, tstop_us=2000, T=9.765625):
    """SC-PGA phases: phi1 sample+reset first half, phi2 transfer."""
    p1, p2 = [(0, vdd)], [(0, 0)]
    k = 0
    while k * T < tstop_us:
        t0 = k * T
        p1 += [(t0 + T/2 - 0.12, vdd), (t0 + T/2 - 0.10, 0),
               (t0 + T - 0.12, 0), (t0 + T - 0.10, vdd)]
        p2 += [(t0 + T/2 - 0.02, 0), (t0 + T/2, vdd),
               (t0 + T - 0.22, vdd), (t0 + T - 0.20, 0)]
        k += 1
    f = lambda p: "PWL(" + " ".join(f"{a:.4f}u {b}" for a, b in p) + ")"
    return f"Vphi1 phi1 0 {f(p1)}\nVphi2 phi2 0 {f(p2)}\n"

SC_NET = """
.model swsc sw(vt=0.5 vh=0.05 ron=100 roff=1e12)
Scsin vin csl phi1 0 swsc
Scsvcm vcm csl phi2 0 swsc
Cs csl n1 8p
Cf out n1 1p
Csv sv n1 0.25p
Cl out 0 22p
Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn chop chop_b ota_chop
"""
# note: pga_tran adds Srst out n1 rst with rst PWL 0-2us only; for SC
# deck rst is re-purposed below via rst_period=T/2? No: Srst control
# node is 'rst'; we instead drive reset through phi1 by aliasing:
# extra adds a second reset switch Srst2 out n1 phi1.

def make_batches(pga_tran):
    return {
 "arch1": lambda: [
    # A1 continuous servo: LPF sense tau=100us, Gm=100nS current into n1
    pga_tran("a1_tt_cont_servo_gm100n_tau100u", tstop_us=1000, step_ns=5,
             extra=("Rsens out sens 1Meg\nCsens sens 0 100p\n"
                    "Bservo vdd n1 I={100n*(v(sens)-1.65)}\n")),
    # B1 drift comp: fixed +524pA into n1 (trimmed to tt measured)
    pga_tran("b1_tt_comp_current_524p", extra="Icomp vdd n1 524p\n"),
    # B2 drift comp: SC charge packet +5.115fC/cycle into n1
    pga_tran("b2_tt_comp_packet_5p1fc", extra=packet_pwl()),
 ],
 "arch2": lambda: [
    # C1 periodic reset every chop cycle, DC input
    pga_tran("c1_tt_periodic_reset_Tchop", rst_period=9.765625,
             rst_width=0.5),
    # C2 SC-PGA/CDS reset architecture, static OTA (no chop),
    # 500Hz 20mVpk sine, sampled at end of phi2
    pga_tran("c2_tt_sc_pga_cds_sine500", tstop_us=2000, step_ns=5,
             chop=False, vin="SIN(1.65 0.02 500)", net_override=SC_NET,
             extra=(sc_phases() +
                    ".model swrst2 sw(vt=0.5 vh=0.05 ron=100 roff=1e12)\n"
                    "Srst2 out n1 phi1 0 swrst2\n"),
             fit_sine_hz=500, sample_fit=True),
 ],
}
