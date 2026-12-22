#!/usr/bin/env python3
"""Corrected SCR-stagger extraction (CONTRACT.md). Cycle 0 excluded by
construction in every aggregate; parity/direction split; identical-
transition comparisons assert same cycle set."""
import numpy as np

PERIOD_NS = 3286.0
PHI1_0_NS = 600.0
PHI2_OFF_NS = 610.0
EXTRACT_CYCLES = (1, 2, 3, 4, 5, 6)  # x7 decks; cycle 0 conditioning
LIMITS = {"Q_uv": 500.0, "D_uv": 500.0, "tail_uv": 50.0}


def read_raw(path):
    """ASCII ngspice raw -> (names, float array [npts, nvars])."""
    with open(path, "rb") as f:
        head = b""
        while b"Values:" not in head:
            chunk = f.readline()
            if not chunk:
                raise ValueError(f"no Values: in {path}")
            head += chunk
        rest = f.read()
    names, inv = [], False
    for line in head.decode(errors="replace").splitlines():
        if line.startswith("Variables:"):
            inv = True
            continue
        if inv:
            p = line.split()
            if len(p) >= 2 and p[0].isdigit():
                names.append(p[1])
    arr = np.fromstring(rest, sep=" ")
    nv = len(names)
    arr = arr[: (len(arr) // (nv + 1)) * (nv + 1)].reshape(-1, nv + 1)[:, 1:]
    assert "v(out)" in names, f"v(out) column missing in {path}: {names}"
    return names, arr


def interp_ns(names, arr, col, t_ns):
    j = names.index(col)
    return float(np.interp(t_ns * 1e-9, arr[:, 0], arr[:, j]))


def sign_of(cycle):
    """Even cycle: Vin lo->hi, out rising, s=+1. Odd: falling, s=-1."""
    return 1.0 if cycle % 2 == 0 else -1.0


def direction_of(cycle):
    return "rising" if cycle % 2 == 0 else "falling"


def transitions(names, arr, cycles):
    """Per-cycle e/tail/D. Caller decides cycles; aggregates below
    refuse cycle 0."""
    rows = []
    for c in cycles:
        phi1 = PHI1_0_NS + c * PERIOD_NS
        phi2 = phi1 + PHI2_OFF_NS
        pre = interp_ns(names, arr, "v(out)", phi1 - 10.0)
        row = {"cycle": c, "parity": "even" if c % 2 == 0 else "odd",
               "direction": direction_of(c), "sign": sign_of(c),
               "out_pre_v": pre, "conditioning": c == 0}
        for tag, dt in (("sample", 530.0), ("mid", 1500.0), ("long", 2500.0)):
            v = interp_ns(names, arr, "v(out)", phi2 + dt)
            row[f"out_{tag}_v"] = v
            row[f"e_{tag}_uv"] = (abs(v - pre) - 0.2) * 1e6
        row["tail_uv"] = row["e_long_uv"] - row["e_mid_uv"]
        row["D_uv"] = abs(row["e_sample_uv"] - row["e_long_uv"])
        rows.append(row)
    return rows


def extracted(rows):
    """Rows usable as evidence: cycle>=1 only. Raises if a comparison
    would silently include conditioning cycle 0 via aggregates."""
    return [r for r in rows if r["cycle"] >= 1]


def e_by_cycle(rows):
    return {r["cycle"]: r["e_long_uv"] for r in extracted(rows)}


def identical_cycle_diff(rows_a, rows_b, key="e_long_uv"):
    """Per-cycle diff b-a on identical extracted cycles only."""
    a = {r["cycle"]: r[key] for r in extracted(rows_a)}
    b = {r["cycle"]: r[key] for r in extracted(rows_b)}
    assert set(a) == set(b) and a, f"cycle sets differ: {sorted(a)} vs {sorted(b)}"
    return {c: b[c] - a[c] for c in sorted(a)}


def spread_identical(list_of_rows, cycle):
    """Cross-deck spread at one identical extracted cycle."""
    assert cycle >= 1, "cycle 0 is conditioning: spread is void evidence"
    vals = []
    for rows in list_of_rows:
        m = {r["cycle"]: r["e_long_uv"] for r in rows}
        assert cycle in m
        vals.append(m[cycle])
    return max(vals) - min(vals), vals


def drift(rows):
    """Same-parity e_long drift over extracted cycles."""
    out = {}
    for par in ("even", "odd"):
        seq = [(r["cycle"], r["e_long_uv"]) for r in extracted(rows)
               if r["parity"] == par]
        seq.sort()
        steps = [seq[i + 1][1] - seq[i][1] for i in range(len(seq) - 1)]
        out[par] = {"cycles": [c for c, _ in seq],
                    "e_long_uv": [e for _, e in seq],
                    "steps_uv": steps,
                    "total_uv": (seq[-1][1] - seq[0][1]) if len(seq) > 1 else 0.0,
                    "direction": direction_of(seq[0][0]) if seq else None}
    return out


def kq(rows_minus, rows_base, rows_plus, d_mv, vos_fol_mv,
       k_archived=None):
    """K/Q per CONTRACT §8 over identical extracted cycles."""
    em, e0, ep = (e_by_cycle(r) for r in (rows_minus, rows_base, rows_plus))
    assert set(em) == set(e0) == set(ep) and e0
    cycles = sorted(e0)
    kj = {c: sign_of(c) * (ep[c] - em[c]) / (2.0 * d_mv) for c in cycles}
    mid = {c: (ep[c] + em[c]) / 2.0 - e0[c] for c in cycles}
    k_row = float(np.mean(list(kj.values())))
    parity = {}
    for par, cyc in (("rising", [c for c in cycles if c % 2 == 0]),
                     ("falling", [c for c in cycles if c % 2 == 1])):
        ks = [kj[c] for c in cyc]
        parity[par] = {"cycles": cyc, "K_uv_per_mv": ks,
                       "K_mean": float(np.mean(ks)),
                       "range_pct": (max(ks) - min(ks)) / np.mean(ks) * 100.0}
    def q_of(k_for_cycle):
        q = {c: e0[c] - sign_of(c) * k_for_cycle(c) * vos_fol_mv for c in cycles}
        return q, max(abs(v) for v in q.values())
    q, Q = q_of(lambda c: k_row)
    q_par, Q_par = q_of(lambda c: parity[direction_of(c)]["K_mean"])
    res = {"cycles": cycles, "d_mv": d_mv, "vos_fol_mv": vos_fol_mv,
           "e_minus_uv": em, "e_base_uv": e0, "e_plus_uv": ep,
           "K_j_uv_per_mv": kj, "K_row_uv_per_mv": k_row,
           "K_parity": parity,
           "K_parity_diff_pct": abs(parity["rising"]["K_mean"]
                                    - parity["falling"]["K_mean"]) / abs(k_row) * 100.0,
           "midpoint_resid_uv": mid,
           "midpoint_absmax_uv": max(abs(v) for v in mid.values()),
           "q_uv": q, "Q_uv": Q, "Q_parityK_uv": Q_par,
           "D_uv": max(r["D_uv"] for r in extracted(rows_base)),
           "tail_absmax_uv": max(abs(r["tail_uv"]) for r in extracted(rows_base)),
           "drift_base": drift(rows_base)}
    if k_archived is not None:
        _, res["Q_archivedK_uv"] = q_of(lambda c: k_archived)
    res["limits"] = LIMITS
    res["within_limits"] = bool(Q <= LIMITS["Q_uv"] and res["D_uv"] <= LIMITS["D_uv"]
                                and res["tail_absmax_uv"] <= LIMITS["tail_uv"])
    return res
