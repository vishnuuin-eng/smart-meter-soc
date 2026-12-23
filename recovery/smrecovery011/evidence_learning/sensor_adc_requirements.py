#!/usr/bin/env python3
"""SM-RECOVERY-011 sensor-to-ADC requirements (analytic only, 0 sims).

Owner-preserved target: SNDR >= 85 dB in 500 Hz at 20 mVpk AFE input.
This script does NOT relax it.  It separates (a) that waveform SNDR
target from (b) Class-1 energy accuracy, and derives gain ranges for
the 500 uohm shunt mapping given in the task, reconciled against the
older OPTION_A scaling (5.333 mVpk/Arms) still in the tree.

Conventions (ambiguity in 010 corrected here): currents are Arms
unless marked Apk.  Vpk = sqrt(2)*Irms*Rsh.  Hence 20 mVpk on
500 uohm <=> 28.28 Arms (40.0 Apk) = 2.83*Ib for Ib=10 A, and
42.43 mVpk at Imax=60 Arms.  ADC FS = 400 mVpk (OPTION_A), usable
target <= 0.80 FS = 320 mVpk.  Downstream (post-PGA) input-referred
noise 3.25 uVrms and PGA max 0.683679 uVrms from 009 adc_budget.json.
"""
import json, math, pathlib

HERE = pathlib.Path(__file__).parent
SQ2 = math.sqrt(2.0)
RSH = 500e-6
IB, IMAX, UN = 10.0, 60.0, 230.0
FS_MVPK = 400.0
DOWNSTREAM_UV = 3.25
PGA_MAX_UV = 0.683679
SNDR_DB, BAND_HZ, TARGET_MVPK = 85.0, 500.0, 20.0


def nd_for_sndr(vpk_mV, sndr_dB=SNDR_DB):
    """Total input-referred noise (uVrms) for SNDR at a sine amplitude."""
    return vpk_mV / SQ2 * 1000.0 / 10 ** (sndr_dB / 20.0)


def sndr_dB(vpk_mV, nd_uV):
    return 20 * math.log10(vpk_mV / SQ2 * 1000.0 / nd_uV)


def energy_noise_pct(vpk_mV, nd_uV, t_s, pf=1.0, band_hz=BAND_HZ):
    """1-sigma active-energy error (%) from uncorrelated current-channel
    noise after averaging T seconds.  Instantaneous relative noise
    nd/Vrms, reduced by sqrt(2*B*T) (white noise, ENBW of a T-second
    boxcar average), divided by PF (P scales with PF, noise does not).
    Systematic gain/phase/offset/nonlinearity are NOT in this term."""
    inst = nd_uV / (vpk_mV / SQ2 * 1000.0)
    return 100.0 * inst / pf / math.sqrt(2.0 * band_hz * t_s)


def rows():
    pts = [("0.004Ib starting", 0.04), ("0.05Ib", 0.5), ("0.1Ib", 1.0),
           ("0.2Ib", 2.0), ("0.5Ib", 5.0), ("Ib", IB), ("2Ib", 20.0),
           ("20mVpk point", TARGET_MVPK / 1000.0 / (SQ2 * RSH)),
           ("4Ib", 40.0), ("Imax=6Ib", IMAX)]
    out = []
    for label, i_rms in pts:
        vpk = SQ2 * i_rms * RSH * 1000.0          # mVpk at AFE input
        out.append({
            "point": label, "i_rms_A": round(i_rms, 4),
            "i_pk_A": round(SQ2 * i_rms, 3),
            "afe_in_mVpk": round(vpk, 4),
            "afe_in_uVrms": round(vpk / SQ2 * 1000.0, 1),
            "pga_x8_out_mVpk": round(8 * vpk, 3),
            "pga_x8_pct_FS400": round(100 * 8 * vpk / FS_MVPK, 3),
            "gain_to_20mVpk_adc": round(20.0 / vpk, 2),
            "gain_to_201mVpk_adc": round(201.0 / vpk, 2),
            "gain_max_no_clip_320mVpk": round(320.0 / vpk, 2),
            "nd_max_uVrms_for_85dB_here": round(nd_for_sndr(vpk), 4),
            "sndr_dB_if_nd_3p25uV": round(sndr_dB(vpk, DOWNSTREAM_UV), 2),
            "p_W_pf1": UN * i_rms, "p_W_pf0p5": UN * i_rms * 0.5,
        })
    return out


def main():
    r = rows()
    nd_target = nd_for_sndr(TARGET_MVPK)
    # Minimum PGA gain so downstream noise alone fits the 20 mV/85 budget
    gain_min = {f"pga_nd_{x}uV": round(
        DOWNSTREAM_UV / math.sqrt(nd_target**2 - x**2), 3)
        for x in (0.0, 0.3, 0.5, PGA_MAX_UV)}
    # Energy-noise at the lowest accuracy point (0.05Ib) and at Ib,
    # with (i) target noise, (ii) today's downstream-only floor 3.25 uV
    # (72.8 dB ceiling at 20 mVpk), PF 1 and 0.5, T = 1 s / 10 s.
    energy = {}
    for label, i_rms in (("0.05Ib", 0.5), ("0.1Ib", 1.0), ("Ib", IB),
                         ("20mVpk_pt", 28.284), ("starting_0.004Ib", 0.04)):
        vpk = SQ2 * i_rms * RSH * 1000.0
        energy[label] = {
            f"nd{nd}uV_pf{pf}_T{t}s_pct": round(energy_noise_pct(vpk, nd, t, pf), 6)
            for nd in (round(nd_target, 4), DOWNSTREAM_UV)
            for pf in (1.0, 0.5) for t in (1, 10)}
    doc = {
        "schema": "smrecovery011.sensor_adc_requirements/1",
        "analytic_only_sims": 0,
        "owner_preserved_target": "SNDR>=85dB/500Hz at 20mVpk AFE input (NOT relaxed)",
        "assumptions": {
            "meter": "230V 10(60)A, Ib=10A Imax=60A (prior tree assumption)",
            "shunt_ohm": RSH, "shunt_P_W_at_Imax": IMAX**2 * RSH,
            "sensitivity_mVpk_per_Arms": round(SQ2 * RSH * 1000, 4),
            "adc_FS_mVpk": FS_MVPK, "usable_mVpk": 320.0,
            "downstream_nd_uVrms": DOWNSTREAM_UV,
            "pga_input_noise_max_uVrms": PGA_MAX_UV,
            "class1_reference": "nominal +-1% / internal proposed 0.5%; "
                                "licensed IS16444/IEC limits TBD (SM-P2-STANDARDS), "
                                "no compliance claim",
        },
        "reconciliation_two_scalings_in_tree": {
            "shunt_500uohm": "0.7071 mVpk/Arms; 20mVpk=28.28Arms=2.83Ib; "
                             "Imax 42.43mVpk, PGAx8=339mVpk=0.85FS",
            "option_A_assumed": "5.333 mVpk/Arms; 20mVpk=3.75Arms=0.375Ib; "
                                "Imax 320mVpk=0.80FS at gain1",
            "invariant": "20mVpk/85dB and nd<=0.795uVrms are AFE-input "
                         "quantities; which current they correspond to "
                         "depends on the unselected sensor. Sensor "
                         "selection must freeze one scaling before any "
                         "current-referred claim.",
        },
        "table_currents_to_amplitude_gain": r,
        "gain_requirements": {
            "current_channel": "fixed PGA x8 covers 0.04..60A in one range "
                "(63.5dB); x8 out 0.226mVpk@starting .. 339mVpk@Imax "
                "(0.85FS, crest-factor headroom only 1.18x - harmonics/"
                "crest at Imax unbudgeted, flag). Gain1 bypass never "
                "needed on shunt scaling; required on voltage channel.",
            "voltage_channel": "divider 1618:1 -> 201mVpk@230Vrms, gain1; "
                "231mVpk@1.15Un (0.58FS), headroom 1.73x to FS.",
            "gain4_insufficient_for_target": "downstream 3.25/4=0.8125uV "
                "> total budget 0.7953uV: gain4 cannot meet 20mV/85 even "
                "with a noiseless PGA.",
            "min_pga_gain_vs_pga_noise": gain_min,
            "optional_low_current_range": "x32/x64 below ~2A would raise "
                "low-current SNDR by 12/18dB but adds switching, cal and "
                "area; NOT required for energy accuracy (below); only "
                "for a waveform/THD spec at low current, if one is imposed.",
        },
        "sndr_vs_energy": {
            "nd_max_total_uVrms_20mV_85dB": round(nd_target, 6),
            "rel_noise_at_target_pct_inst": round(
                100 * nd_target / (TARGET_MVPK / SQ2 * 1000), 6),
            "energy_noise_pct_1sigma": energy,
            "coherent_distortion_bound_pct": {
                "85dB": round(100 * 10 ** (-85 / 20), 6),
                "72.8dB_ceiling": round(100 * 10 ** (-72.77 / 20), 6),
                "note": "worst case if all distortion power aligns with "
                        "voltage harmonics in the product; still <<0.5%"},
            "verdict": "20mVpk/85dB is NOT analytically required for "
                "Class-1 energy accuracy: even at today's 3.25uV floor "
                "(72.8dB at 20mVpk) the averaged energy-noise term at "
                "0.05Ib, PF0.5, 1s is ~0.08% (see table) and falls as "
                "1/sqrt(T) and 1/I; at Ib it is ~0.004%. Energy accuracy "
                "is dominated by systematic terms SNDR does not bound: "
                "gain drift/bandgap TC (0.203% in 009 R-EN), sensor phase "
                "residual, offset/creep at starting current, INL. "
                "Conversely 85dB SNDR alone does not prove Class 1. "
                "The target IS required if a waveform-fidelity/THD/"
                "harmonic spec at 20mVpk is imposed, and it remains the "
                "owner-preserved design target regardless - preserved, "
                "not relaxed, by this analysis. Starting/creep are "
                "governed by absolute offset+noise floor at 28uVpk, not "
                "by SNDR at 28A.",
        },
    }
    (HERE / "sensor_adc_requirements.json").write_text(
        json.dumps(doc, indent=1) + "\n")
    print(json.dumps(doc, indent=1))


if __name__ == "__main__":
    main()
