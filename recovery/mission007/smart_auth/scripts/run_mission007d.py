#!/usr/bin/env python3
"""MISSION007 workstream D: auth reconcile + chop-cold bounded sweep.
Cap: 5 ngspice decks. No reserved gates (POR42/C35/PhaseB/screen14/
foundry/adoption/freeze) touched. No push.
Predeclared predictions (before running):
 P1 signed pair-avg decreases monotonically with ideal nb over
    {1.45,1.52[M],1.58,1.61,1.65,1.70,1.791[M]} BBM20 cold.
 P2 zero crossing in 1.58-1.62 V (cancellation point, not robustness).
 P3 -500 uV gate crossing in 1.64-1.74 V.
 P4 replicate 1.58 V reproduces mission005 +35.9 uV within 1 uV.
"""
import hashlib, json, math, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent          # smart_auth/
REC = HERE.parent.parent                                # recovery/
SRC = REC / "mission005/learning_smart/decks/chop_cold_bbm20_idealnb1520.spice"
CAP = 5
ledger = []

def extract(raw: Path):
    import numpy as np
    txt = raw.read_text(); head, vals = txt.split("Values:", 1)
    nv = int([l for l in head.splitlines() if l.startswith("No. Variables")][0].split(":")[1])
    names, inv = [], False
    for l in head.splitlines():
        if l.startswith("Variables:"): inv = True; continue
        if inv:
            p = l.split()
            if len(p) >= 2 and p[0].isdigit(): names.append(p[1])
    arr = np.fromstring(vals, sep=" ").reshape(-1, nv + 1)[:, 1:]
    idx = {n: i for i, n in enumerate(names)}; t = arr[:, 0]
    at = lambda node, ts: float(np.interp(ts, t, arr[:, idx[node]]))
    T_NS = 1220.7031; T = T_NS * 1e-9
    vs = [at("v(out)", n * T + 1140e-9) for n in range(12)]
    dx = [(x - 0.2 * math.copysign(1, x)) * 1e6 for x in np.diff(vs)[3:]]
    pair = [(dx[i] + dx[i + 1]) / 2 for i in range(0, 8, 2)]
    asym = [(at("v(xota.nd1c)", (T_NS - 38 + k * T_NS) * 1e-9 - 5e-9)
             - at("v(xota.nd2c)", (T_NS - 38 + k * T_NS) * 1e-9 - 5e-9)) * 1e3
            for k in range(2, 6)]
    return dict(pair_avg_uv=pair, pair_avg_signed_mean_uv=sum(pair)/len(pair),
                pair_avg_absmax_uv=max(abs(x) for x in pair),
                ripple_pk_mv=max(abs(dx[i] - pair[i // 2]) for i in range(8)) / 1000.0,
                preswap_nd_c_diff_mV=asym,
                asym_mean_mV=sum(asym)/len(asym),
                gate_500uv_pass=bool(max(abs(x) for x in pair) <= 500))

def run_one(v_mv):
    assert len(ledger) < CAP, "cap exceeded"; ledger.append(v_mv)
    name = f"chop_cold_bbm20_idealnb{v_mv}"
    body = SRC.read_text().replace("chop_cold_bbm20_idealnb1520", name)
    body = re.sub(r"Vnb nb_cascn 0 [\d.]+", f"Vnb nb_cascn 0 {v_mv/1000}", body)
    body = re.sub(r"write \S+\.raw", f"write {HERE}/decks/{name}.raw", body)
    deck = HERE / "decks" / f"{name}.spice"; deck.write_text(body)
    t0 = time.time()
    r = subprocess.run(["ngspice", "-b", str(deck)], capture_output=True, text=True, timeout=900)
    (HERE / "logs" / f"{name}.log").write_text(r.stdout + r.stderr)
    out = extract(HERE / "decks" / f"{name}.raw")
    out.update(nb_V=v_mv/1000, wall_s=round(time.time()-t0, 2), rc=r.returncode)
    (HERE / "decks" / f"{name}.raw").unlink()  # regenerable
    print(name, round(out["pair_avg_signed_mean_uv"], 1), "uV asym",
          round(out["asym_mean_mV"], 1), "mV", flush=True)
    return name, out

def auth_local():
    stage = REC / "mission006_stage/recovery"
    live_rec = json.loads((REC / "mission005/auth/results.json").read_text())["live_sha256"]
    rows = {}
    for p in sorted((stage / "mission").rglob("*.py")):
        rel = str(p.relative_to(stage / "mission"))
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        blob = hashlib.sha1(b"blob " + str(len(p.read_bytes())).encode()
                            + b"\0" + p.read_bytes()).hexdigest()
        live = REC / "mission" / rel
        rows[rel] = dict(sha256=h, git_blob=blob, size=p.stat().st_size,
                         live_match=live.exists() and hashlib.sha256(live.read_bytes()).hexdigest() == h,
                         mission005_record_match=live_rec.get(rel) == h)
    # live auth set not in stage (the residual sync gap)
    missing = []
    for pat in ("authorization.py", "execution_control.py", "agents.py", "loop.py", "kpi.py"):
        for p in sorted((REC / "mission").rglob(pat)):
            rel = str(p.relative_to(REC / "mission"))
            if rel not in rows:
                missing.append(dict(path=rel, sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
                                    size=p.stat().st_size))
    return rows, missing

if __name__ == "__main__":
    rows, missing = auth_local()
    print("stage auth files:", len(rows), "all live+record match:",
          all(r["live_match"] and r["mission005_record_match"] for r in rows.values()))
    print("live auth files absent from stage:", [m["path"] for m in missing])
    with ThreadPoolExecutor(max_workers=5) as ex:
        chop = dict(ex.map(run_one, [1450, 1580, 1610, 1650, 1700]))
    res = dict(schema="mission007/smart_auth/1.0", ngspice_cap=CAP,
               ngspice_invocations=len(ledger), chop_new=chop,
               stage_auth=rows, live_auth_absent_from_stage=missing)
    (HERE / "chop_auth_raw.json").write_text(json.dumps(res, indent=1))
    print("wrote chop_auth_raw.json")
