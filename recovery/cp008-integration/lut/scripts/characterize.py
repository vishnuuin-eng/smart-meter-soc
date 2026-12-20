#!/usr/bin/env python3
"""CP008 part2: bounded GF180 gm/ID LUT characterization (smart-meter-side,
open-PDK evidence; NOT AEIC G0). ngspice-42, gf180mcuD rev 354ca965.
Grid: nfet/pfet_03v3 x typical/ss/ff x L[0.5..8, 9 log pts]um x Vds_or
[0.2..3.3, 11 pts]V (densified after holdout v1 ID/gds p95 miss) x Vgs_or 0.30..2.00 step 0.025V.
W=10um, Vsb=0, T=27C only. Oriented voltages positive magnitudes."""
import subprocess, re, json, hashlib, time, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NG = os.path.expanduser("~/workspace/tools/ngspice/bin/ngspice")
PDK = os.path.expanduser("~/workspace/pdk/gf180mcuD/libs.tech/ngspice")
DEVICES = ["nfet_03v3", "pfet_03v3"]; CORNERS = ["typical", "ss", "ff"]
LS = [0.5, 0.7, 1.0, 1.4, 2.0, 2.8, 4.0, 5.6, 8.0]
VDS = [0.2, 0.3, 0.4, 0.55, 0.7, 1.0, 1.3, 1.65, 2.0, 2.5, 3.3]
VGS = np.round(np.arange(0.30, 2.0001, 0.025), 4); W_UM = 10.0
PARAMS = ["id", "gm", "gds", "gmbs", "vth", "vdsat", "cgg", "cgs", "cgd"]

def deck(dev, corner, l_um, vds_or, vgs_list, w_um=W_UM):
    # fingered instantiation as in OTA decks: finger width <=10um, par=m.
    # Single-finger W~225um has no valid GF180 model bin (ngspice error,
    # measured in holdout) -- total-W scaling is via fingers only.
    import math as _m
    m = max(1, _m.ceil(w_um/10.0)); w_f = w_um/m
    sgn = 1.0 if dev.startswith("n") else -1.0
    lines = [f"* lut {dev} {corner} L={l_um} Vds_or={vds_or} W={w_um}",
             f".include {PDK}/design.ngspice",
             f".lib {PDK}/sm141064.ngspice {corner}",
             f"Vd d 0 {sgn*vds_or}", f"Vg g 0 {sgn*vgs_list[0]}",
             f"Xdut d g 0 0 {dev} w={w_f}u l={l_um}u m={m} par={m}",
             ".control"]
    for v in vgs_list:
        lines += [f"alter Vg = {sgn*v:.6g}", "op", f"echo PT {v:.6g}",
                  "print " + " ".join(f"@m.xdut.m0[{p}]" for p in PARAMS)]
    lines += [".endc", ".end", ""]
    return "\n".join(lines)

def run_deck(text):
    p = subprocess.run([NG, "-b", "/dev/stdin"], input=text, capture_output=True,
                       text=True, timeout=300)
    pts, cur = {}, None
    for line in p.stdout.splitlines():
        m = re.match(r"PT ([\d.]+)", line)
        if m: cur = float(m.group(1)); pts[cur] = {}
        m = re.match(r"@m\.xdut\.m0\[(\w+)\] = ([-\d.e+]+)", line)
        if m and cur is not None: pts[cur][m.group(1)] = float(m.group(2))
    return pts, p.stdout, p.returncode

def main():
    t0 = time.time(); rows = []; deck_hashes = {}
    for dev in DEVICES:
        for corner in CORNERS:
            for l_um in LS:
                for vds in VDS:
                    text = deck(dev, corner, l_um, vds, VGS)
                    key = f"{dev}_{corner}_L{l_um}_Vds{vds}"
                    deck_hashes[key] = hashlib.sha256(text.encode()).hexdigest()
                    pts, out, rc = run_deck(text)
                    assert rc == 0 and len(pts) == len(VGS), (key, rc, len(pts))
                    for v in VGS:
                        q = pts[float(v)]
                        assert all(k in q for k in PARAMS), (key, v, q)
                        rows.append([dev, corner, l_um, vds, float(v)] +
                                    [q[p] for p in PARAMS])
            print(dev, corner, "done", round(time.time()-t0, 1), "s", flush=True)
    hdr = "device,corner,l_um,vds_or_v,vgs_or_v," + ",".join(PARAMS)
    with open(f"{ROOT}/data/lut_raw.csv", "w") as f:
        f.write(hdr + "\n")
        for r in rows:
            f.write(",".join(str(x) if isinstance(x, str) else repr(x) for x in r) + "\n")
    # sanity: oriented magnitudes
    arr = {(r[0], r[1]): [] for r in rows}
    for r in rows: arr[(r[0], r[1])].append(r)
    sanity = {}
    for k, rs in arr.items():
        ids = np.array([abs(r[5]) for r in rs]); gms = np.array([r[6] for r in rs])
        sanity[f"{k[0]}/{k[1]}"] = dict(id_abs_min=float(ids.min()),
            id_abs_max=float(ids.max()), gm_min=float(gms.min()),
            gm_id_max=float(np.max(gms/ids)), gm_id_min=float(np.min(gms/ids)))
    meta = dict(kind="smart_meter_side_open_pdk_evidence_not_aeic_g0",
        ngspice="ngspice-42 (~/workspace/tools/ngspice/bin/ngspice)",
        pdk="gf180mcuD open_pdks rev 354ca965b3ea7bc881dc849e27f00d1e1d7a2376",
        devices=DEVICES, corners=CORNERS, l_um=LS, vds_or_v=VDS,
        vgs_or_v=[float(VGS[0]), float(VGS[-1]), 0.025], w_um=W_UM,
        vsb_v=0.0, temp_c=27.0, n_points=len(rows),
        wall_s=round(time.time()-t0, 1), deck_sha256=deck_hashes, sanity=sanity)
    json.dump(meta, open(f"{ROOT}/data/lut_meta.json", "w"), indent=1)
    print(json.dumps({k: meta[k] for k in ("n_points", "wall_s", "sanity")}, indent=1))

if __name__ == "__main__":
    main()
