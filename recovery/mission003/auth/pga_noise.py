"""MISSION003-A PGA noise reference-plane correction (fixes D012).

Old physical_adc.adc_options() computed, for PGA options at 20 mV:
    nd20 = sqrt((fl*fr)^2 + (nf*nff)^2 + add^2) / g
dividing the PGA's OWN added noise `add` by the PGA gain g. That is only
valid if `add` is referred to the ADC input (PGA output plane). The
option table's add_nd_uv (0.4-0.5 uV) is a PGA input-referred figure
(a chopped PGA referred to its output would be g x larger); on that
plane it must NOT be divided by g. Correct input-referred ND at the
sensor/PGA-input plane:
    nd_in^2 = ((fl*fr)^2 + (nf*nff)^2) / g^2  +  add_in^2
i.e. ADC-plane noise is divided by g, PGA input-referred noise is not.
Plane is an explicit required argument here; ambiguous plane = error,
not a silent default. Anchors as-file [M/S]: f1 SNDR 78.6 dB @201 mVpk,
non-flicker ND 3.25 uVrms. Screening arithmetic only [S], not silicon.
"""
import math

SNDR_F1_DB, ND_NONFLICKER_UV, AMP1_MVPK = 78.6, 3.25, 201.0

def flicker_nd_uv():
    tot = AMP1_MVPK / math.sqrt(2) * 1000 / 10 ** (SNDR_F1_DB / 20)
    return math.sqrt(max(tot ** 2 - ND_NONFLICKER_UV ** 2, 0))

def sndr_db(amp_mvpk, nd_uv):
    return 20 * math.log10(amp_mvpk / math.sqrt(2) * 1000 / nd_uv)

def pga_nd20_uv(*, fl_resid, nf_factor, gain, add_nd_uv, add_plane):
    """Input-referred ND (uVrms) at 20 mV range. add_plane is REQUIRED:
    'pga_input' (not divided by gain) or 'adc_input' (divided by gain)."""
    if gain <= 0: raise ValueError("gain must be positive")
    adc_plane2 = (flicker_nd_uv() * fl_resid) ** 2 + (ND_NONFLICKER_UV * nf_factor) ** 2
    if add_plane == "pga_input":
        return math.sqrt(adc_plane2 / gain ** 2 + add_nd_uv ** 2)
    if add_plane == "adc_input":
        return math.sqrt(adc_plane2 + add_nd_uv ** 2) / gain
    raise ValueError(f"unknown noise reference plane: {add_plane!r} (deny ambiguous)")

# PGA rows from physical_adc.py option table (name, fr, nff, g, add_uv)
PGA_ROWS = [("pga_chopped_x8", 1.0, 1.0, 8, 0.4),
            ("pga_chopped_x10", 1.0, 1.0, 10, 0.5),
            ("pga_x8_plus_chop_adc", 0.10, 1.05, 8, 0.5)]

def corrected_table():
    rows = []
    for name, fr, nff, g, add in PGA_ROWS:
        nd_new = pga_nd20_uv(fl_resid=fr, nf_factor=nff, gain=g,
                             add_nd_uv=add, add_plane="pga_input")
        nd_old = pga_nd20_uv(fl_resid=fr, nf_factor=nff, gain=g,
                             add_nd_uv=add, add_plane="adc_input")
        rows.append({"option": name, "gain": g, "add_nd_uv": add,
                     "add_plane_assumed": "pga_input",
                     "nd20_old_uv": round(nd_old, 4), "sndr20_old_db_S": round(sndr_db(20, nd_old), 2),
                     "nd20_corrected_uv": round(nd_new, 4),
                     "sndr20_corrected_db_S": round(sndr_db(20, nd_new), 2),
                     "passes_20mv_85db_S": sndr_db(20, nd_new) >= 85,
                     "margin_db_S": round(sndr_db(20, nd_new) - 85, 2)})
    return {"schema": "mission003-a/pga-noise-correction/1.0",
            "anchors": {"sndr_f1_db": SNDR_F1_DB, "nd_nonflicker_uv": ND_NONFLICKER_UV,
                        "flicker_nd_uv": round(flicker_nd_uv(), 4)},
            "formula_corrected": "nd_in^2 = ((fl*fr)^2+(nf*nff)^2)/g^2 + add_in^2",
            "superseded": "pga_x8_plus_chop_adc sndr20 89.44 dB [S] -> 86.25 dB [S] "
                          "if 0.5 uV is PGA input-referred; margin 4.44 -> 1.25 dB",
            "caveat": "If 0.5 uV were ADC-plane, old value stands; plane must be "
                      "confirmed by PGA design spec before any pass claim. "
                      "Screening [S] only; 20 mV FAIL on silicon path retained.",
            "rows": rows}

if __name__ == "__main__":
    import json; print(json.dumps(corrected_table(), indent=1))
