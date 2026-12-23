#!/usr/bin/env python3
"""Mission021 failing-first probe: appendix defects in Mission020.

Zero simulations, counting fakes / synthetic raw only.  Each check
ASSERTS THE OLD (defective) Mission020 behaviour; exit 0 means every
defect was reproduced against the frozen mission020 code, which is
the failing-first evidence runner021 must close:

 1. second attempt_id for the SAME deck spends again (lifecycle
    budget=2, resume with a new attempt_id, same deck_id);
 2. lost state file -> second debit for the same run/attempt/deck
    (delete lifecycle_state.json, ordinary entry spends again);
 3. stale sentinel raw is silently overwritten (fourdeck_fake does
    not refuse a pre-existing raw in the workdir);
 4. silent launcher rc=0 writing nothing passes on stale raw, and
    rc=False passes (False != 0 is False in fourdeck_fake);
 5. receipt.json as a directory still passes (_write_receipt
    swallows OSError; receipt persistence is not required).

Run: python3 probe021.py   (writes only to a temp dir)
"""
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECOVERY = HERE.parents[1]
sys.path.insert(0, str(RECOVERY / "mission020" / "lifecycle"))
sys.path.insert(0, str(RECOVERY / "mission020" / "measurement"))

import fourdeck_fake as F            # noqa: E402
import run_lifecycle as L            # noqa: E402
from extractor020 import T_NS        # noqa: E402

TARGETS = {d["name"]: d for d in (
    {"name": "pair_core125_s105_ff125", "D": -572.86},
    {"name": "pair_core125_s109_ff125", "D": -548.01},
    {"name": "pair_core125_s105_ffm40", "D": 38.09},
    {"name": "pair_core125_s109_ffm40", "D": 86.84},
)}


def make_raw(dx_uv):
    """Synthetic ngspice ASCII raw, plateau trace, D == dx_uv."""
    signs = (+1, -1, +1, -1, +1, -1, +1, -1)
    vs = [1.65 + 0.2]
    for n in range(1, 12):
        step = 0.2 if n % 2 == 0 else -0.2
        resid = dx_uv / 1e6 if n >= 4 else 0.0
        vs.append(vs[-1] + step + resid)
    times, volts, t = [], [], 0.0
    while t <= 12 * T_NS + 1e-9:
        times.append(t * 1e-9)
        volts.append(vs[min(int(t // T_NS), 11)])
        t += 0.5
    head = ["Title: synthetic021-probe", "Date: Wed Dec 23 00:00:00 2026",
            "Plotname: Transient Analysis", "Flags: real",
            "No. Variables: 3", f"No. Points: {len(times)}",
            "Variables:", "\t0\ttime\ttime", "\t1\ti(vdd)\tcurrent",
            "\t2\tv(out)\tvoltage", "Values:"]
    body = []
    for p, (tt, vv) in enumerate(zip(times, volts)):
        body.append(f" {p}\t{tt:.15e}")
        body.append(f"\t{-0.00123:.15e}")
        body.append(f"\t{vv:.15e}")
        body.append("")
    return "\n".join(head + body) + "\n"


def raws():
    return {name: make_raw(v["D"]) for name, v in TARGETS.items()}


def expected():
    return {name: v["D"] for name, v in TARGETS.items()}


def lifecycle_entry(storage, attempt_id, launcher, resume, budget=2):
    return L.run_lifecycle(
        storage, run_id="probe021", resume=resume,
        permission=L.make_permission("probe021", attempt_id, "deckX"),
        request=L.make_request(attempt_id, "deckX"),
        launcher=launcher, gate_checker=lambda: True, budget=budget)


def main():
    tmp = Path(tempfile.mkdtemp(prefix="probe021-"))
    reproduced = []
    try:
        # 1. Second attempt, same deck, spends again.
        launcher = L.CountingFakeLauncher(metric_value_uv=100.0)
        r1 = lifecycle_entry(tmp / "s1", "a1", launcher, resume=False)
        r2 = lifecycle_entry(tmp / "s1", "a2", launcher, resume=True)
        assert r1["verdict"] == L.VERDICT_PASS, r1
        assert r2["verdict"] == L.VERDICT_PASS, r2
        assert launcher.calls == 2 and r2["spent"] == 2, (launcher.calls, r2)
        reproduced.append(
            "DEFECT1 second attempt same deck spends again: "
            f"calls={launcher.calls} spent={r2['spent']} verdict={r2['verdict']}")

        # 2. Lost state -> second debit, same run/attempt/deck.
        launcher = L.CountingFakeLauncher(metric_value_uv=100.0)
        r1 = lifecycle_entry(tmp / "s2", "a1", launcher, resume=False)
        assert r1["verdict"] == L.VERDICT_PASS and launcher.calls == 1
        (tmp / "s2" / L.STATE_NAME).unlink()      # state lost
        r2 = lifecycle_entry(tmp / "s2", "a1", launcher, resume=False)
        assert r2["verdict"] == L.VERDICT_PASS, r2
        assert launcher.calls == 2, launcher.calls
        reproduced.append(
            "DEFECT2 lost state second debit: "
            f"calls={launcher.calls} verdict={r2['verdict']} "
            "(same run/attempt/deck paid twice)")

        # 3. Stale sentinel raw silently overwritten.
        work = tmp / "s3"
        sentinel = work / "pair_core125_s105_ff125" / \
            "pair_core125_s105_ff125.raw"
        sentinel.parent.mkdir(parents=True)
        sentinel.write_text("STALE-SENTINEL-DO-NOT-OVERWRITE\n")
        fake = F.CountingFakeSimulator(raws())
        receipt = F.run_four_deck_fake(work, fake, expected())
        assert receipt["status"] == "PASS_SYNTHETIC_FAKE_ONLY", receipt
        assert "STALE-SENTINEL" not in sentinel.read_text()
        reproduced.append(
            "DEFECT3 stale sentinel overwritten: pre-existing raw "
            f"replaced without refusal, status={receipt['status']}")

        # 4a. Silent rc=0 launcher, writes nothing, passes on stale raw.
        work = tmp / "s4"
        for name, text in raws().items():
            p = work / name / f"{name}.raw"
            p.parent.mkdir(parents=True)
            p.write_text(text)
        class SilentFake:
            is_fake = True
            def __init__(self):
                self.calls = 0
            def __call__(self, invocation, fake_raw_path):
                self.calls += 1
                return {"rc": 0, "stdout": "silent"}   # writes nothing
        silent = SilentFake()
        receipt = F.run_four_deck_fake(work, silent, expected())
        assert receipt["status"] == "PASS_SYNTHETIC_FAKE_ONLY", receipt
        reproduced.append(
            "DEFECT4a silent launcher rc=0 no new artifact passes "
            f"on stale raw: calls={silent.calls} status={receipt['status']}")

        # 4b. rc=False passes (bool not excluded in fourdeck_fake;
        # its own CountingFake masks this by returning rc=0, so use
        # a fake that surfaces rc=False at the boundary).
        class FalseRcFake(F.CountingFakeSimulator):
            def __call__(self, invocation, fake_raw_path):
                out = super().__call__(invocation, fake_raw_path)
                out["rc"] = False
                return out
        fake = FalseRcFake(raws())
        receipt = F.run_four_deck_fake(tmp / "s5", fake, expected())
        assert receipt["status"] == "PASS_SYNTHETIC_FAKE_ONLY", receipt
        assert all(d["simulator"]["rc"] is False for d in receipt["decks"])
        reproduced.append(
            "DEFECT4b launcher rc=False passes: "
            f"status={receipt['status']} (False != 0 is False)")

        # 5. receipt.json is a directory: persistence fails, still PASS.
        work = tmp / "s6"
        (work / "receipt.json").mkdir(parents=True)
        fake = F.CountingFakeSimulator(raws())
        receipt = F.run_four_deck_fake(work, fake, expected())
        assert receipt["status"] == "PASS_SYNTHETIC_FAKE_ONLY", receipt
        assert (work / "receipt.json").is_dir()
        reproduced.append(
            "DEFECT5 receipt dir passes: receipt.json is a directory, "
            f"no receipt persisted, status={receipt['status']}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for line in reproduced:
        print(line)
    print(f"PROBE021: {len(reproduced)}/6 appendix defects reproduced "
          "against mission020 (failing-first; runner021 must close all)")
    return 0 if len(reproduced) == 6 else 1


if __name__ == "__main__":
    raise SystemExit(main())
