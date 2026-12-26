#!/usr/bin/env python3
"""Mission094-B: compile+run bias_valid FSM TB, parse, analytic checks.
Rerun: cd mission094_fsm && python3 scripts/run094_fsm.py
"""
import json, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
METER = ROOT.parent.parent  # mission094_fsm -> recovery -> meter
IVERILOG = METER / "recovery/cp002/eda/bin/iverilog"
VVP = pathlib.Path.home() / "workspace/tools/iverilog/bin/vvp"

def main():
    (ROOT / "logs").mkdir(exist_ok=True)
    (ROOT / "results").mkdir(exist_ok=True)
    out_vvp = ROOT / "logs/tb_bias_valid_fsm.vvp"
    cmd = [str(IVERILOG), "-g2005", "-Wall", "-o", str(out_vvp),
           str(ROOT / "src/bias_valid_fsm.v"),
           str(ROOT / "tb/tb_bias_valid_fsm.v")]
    c = subprocess.run(cmd, capture_output=True, text=True)
    (ROOT / "logs/compile.log").write_text(
        "$ " + " ".join(cmd) + "\n" + c.stdout + c.stderr)
    if c.returncode != 0:
        print(c.stdout, c.stderr); sys.exit("compile failed")
    r = subprocess.run([str(VVP), str(out_vvp)],
                       capture_output=True, text=True, timeout=300)
    (ROOT / "logs/tb.log").write_text(r.stdout + r.stderr)
    print(r.stdout)
    if r.returncode != 0:
        print(r.stderr); sys.exit("vvp failed")

    results = []
    for line in r.stdout.splitlines():
        m = re.match(r"RESULT (\S+) (PASS|FAIL|LIMIT) (.*)", line)
        if m:
            results.append({"test": m.group(1), "status": m.group(2),
                            "detail": m.group(3)})
    summ = re.search(r"SUMMARY pass=(\d+) fail=(\d+) limit=(\d+) mon_err=(\d+)",
                     r.stdout)
    overall = "PASS" if "TB_OVERALL PASS" in r.stdout else "FAIL"

    # Analytic [E]: naive AND vs FSM assert time, from 091 t_por and
    # 093 bo behaviour. FSM t_valid = t_final_ok + dwell(300) + sync(~3).
    scenarios = [
        # name, t_naive_and_us, t_final_ok_us, note
        ("r1 ss-40 (por 0.6us)",        0.6,    0.6,   "091 t_por; bo early, never drops"),
        ("r1 tt27 (por 8.5us)",         8.5,    8.5,   "091 t_por"),
        ("r50 ff-40 (por 31.9us)",      31.9,   31.9,  "093 bo never drops fast ramp; naive at vdd~2.1V"),
        ("r200 ff-40 (por 99.6us)",     99.6,   183.0, "bo reassert vdd3.012 at ~183us [E]"),
        ("r1000 ff-40 (por 500.9us)",   500.9,  912.0, "093 bo drops 1.82V, reasserts 3.012V"),
        ("r5000 ff-40 (por 2943us)",    2943.0, 4564.0,"091 t_por; bo reassert 3.012V"),
    ]
    analytic = []
    for name, t_naive, t_ok, note in scenarios:
        t_fsm = t_ok + 303.0
        analytic.append({"scenario": name, "naive_and_us": t_naive,
                         "fsm_valid_us_est": t_fsm,
                         "early_assert_prevented_us": round(t_fsm - t_naive, 1),
                         "note": note})

    # Clock sensitivity [E]: dwell = 300 cycles / f_clk.
    clock_sens = [{"f_clk_mhz": f, "dwell_us": round(300.0 / f, 1)}
                  for f in (0.5, 0.8, 1.0, 1.25, 2.0)]

    data = {
        "overall": overall,
        "summary": {"pass": int(summ.group(1)), "fail": int(summ.group(2)),
                    "limit": int(summ.group(3)),
                    "monitor_errors": int(summ.group(4))} if summ else None,
        "results": results,
        "analytic_naive_vs_fsm": analytic,
        "clock_sensitivity": clock_sens,
        "flops_est": {"state": 2, "counter_300": 9, "ok_sync": 2,
                      "total": 13, "note": "[E] count from RTL, no synth run"},
        "labels": "TB = RTL simulation [M-sim]; analytic = [E] on 091/093 [M]; "
                  "clock 1MHz/dwell300 = [P], clock source [U]",
    }
    (ROOT / "results/results094_fsm.json").write_text(json.dumps(data, indent=2))
    print(json.dumps({k: data[k] for k in
                      ("overall", "summary", "analytic_naive_vs_fsm",
                       "clock_sensitivity")}, indent=2))
    sys.exit(0 if overall == "PASS" else 1)

if __name__ == "__main__":
    main()
