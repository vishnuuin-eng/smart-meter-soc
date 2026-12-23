#!/usr/bin/env python3
"""Mission022 appendix A/B failing-first probe (0 sims, fakes only).

Runs the SAME scenarios against a runner module and asserts either
the defective Mission021 behaviour (--expect defect, the default
target is the frozen mission021 runner) or the fixed Mission022
behaviour (--expect fixed --runner mission022):

  A  valid same-scope BLOCKED permission presented after the first
     deck has committed: 021 refuses it as a permission conflict and
     a stale cleared permission then spends the remaining decks;
     022 persists the stop and stale cleared cannot restart in
     ordinary or resume mode (0 further calls).
  B1 RAW_RECORDED outcome forged in the registry (non-reproducing
     raw, entry rewritten to PASS/complete, checksum recomputed):
     021 receipts/commits the forgery and spends the rest; 022
     recomputes from raw/log before receipt/commit/dispatch and
     blocks with 0 calls.
  B2 log forged after RAW_RECORDED (content + registry log hash +
     checksum updated): 021 commits/continues; 022 blocks, 0 calls.
  B3 forged decision.json while the run is incomplete: 021 ignores
     and overwrites it, spending the rest; 022 blocks, 0 calls.
  B4 3-column raw (time/i(vdd)/v(out) only, the 021 acceptance):
     021 passes/continues; 022 requires the full 23-column
     (time + 22 deck write signals, exact order) raw and stops
     invalid at deck 1 with the rest NOT_RUN.

Run:
  python3 probe022.py --runner mission021 --expect defect
  python3 probe022.py --runner mission022 --expect fixed
Writes only to a temp dir.
"""
import argparse
import hashlib
import importlib.util
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECOVERY = HERE.parents[1]


def load_runner(which):
    if which == "mission021":
        path = RECOVERY / "mission021" / "integrated" / "runner021.py"
    else:
        path = HERE / "runner022.py"
    spec = importlib.util.spec_from_file_location(f"probe_{which}", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


class Adapter:
    def __init__(self, R):
        self.R = R
        self.run = getattr(R, "run021", None) or R.run022
        self.Fake = getattr(R, "CountingFakeSimulator021", None) \
            or R.CountingFakeSimulator022
        self.names = [d["name"] for d in R.DECKS]

    def perm(self, run_id, disposition="cleared"):
        _, sha = self.R.build_manifest(run_id)
        return self.R.make_permission(run_id, sha,
                                      disposition=disposition)

    def cut_after(self, point, deck_name):
        def cut(p, name):
            if p == point and name == deck_name:
                raise self.R.SimulatedCut()
        return cut


def tamper_registry(R, root, mutate):
    path = root / "registry" / "registry.json"
    state = json.loads(path.read_text())
    mutate(state)
    body = {k: v for k, v in state.items() if k != "checksum"}
    state["checksum"] = R._fingerprint(body)
    path.write_text(json.dumps(state, indent=1, sort_keys=True))


def scenario_a(A, tmp, expect):
    R, run_id = A.R, "probe022a"
    root = tmp / "a"
    fake = A.Fake()
    try:
        A.run(root, run_id=run_id, permission=A.perm(run_id),
              simulator=fake,
              cut_hook=A.cut_after("after_commit", A.names[0]))
        raise AssertionError("cut did not fire")
    except R.SimulatedCut:
        pass
    assert fake.calls == 1, fake.calls
    blocked = A.perm(run_id, disposition="blocked")
    d_blocked = A.run(root, run_id=run_id, permission=blocked,
                      simulator=A.Fake())
    fake_ord, fake_res = A.Fake(), A.Fake()
    d_ord = A.run(root, run_id=run_id, permission=A.perm(run_id),
                  simulator=fake_ord)
    d_res = A.run(root, run_id=run_id, permission=A.perm(run_id),
                  simulator=fake_res, resume=True)
    if expect == "defect":
        assert d_blocked["status"] == "REFUSED_PERMISSION_CONFLICT", \
            d_blocked
        assert d_ord["status"] == "REPRODUCTION_PASS_CIRCUIT_FAIL", d_ord
        assert fake_ord.calls == 3, fake_ord.calls
        return (f"A DEFECT blocked-after-first-commit not persisted: "
                f"blocked={d_blocked['status']} then stale cleared "
                f"ordinary={d_ord['status']} calls={fake_ord.calls} "
                f"spent={d_ord['spent_reservations']}")
    assert d_blocked["status"] == "ESCALATED_OWNER_GATE", d_blocked
    assert d_blocked["spent_reservations"] == 1, d_blocked
    assert d_ord["status"] == "ESCALATED_OWNER_GATE", d_ord
    assert d_res["status"] == "ESCALATED_OWNER_GATE", d_res
    assert fake_ord.calls == 0 and fake_res.calls == 0
    assert [d["status"] for d in d_ord["decks"][1:]] == ["NOT_RUN"] * 3
    return (f"A FIXED blocked-after-first-commit persists stop: "
            f"blocked={d_blocked['status']} spent="
            f"{d_blocked['spent_reservations']} stale cleared "
            f"ordinary={d_ord['status']} calls={fake_ord.calls} "
            f"resume={d_res['status']} calls={fake_res.calls}")


def scenario_b1(A, tmp, expect):
    R, run_id = A.R, "probe022b1"
    root = tmp / "b1"
    scenario = {"decks": {A.names[0]: {"D_uv": 0.0}}}  # non-repro raw
    fake = A.Fake(scenario)
    try:
        A.run(root, run_id=run_id, permission=A.perm(run_id),
              simulator=fake,
              cut_hook=A.cut_after("after_raw", A.names[0]))
        raise AssertionError("cut did not fire")
    except R.SimulatedCut:
        pass
    assert fake.calls == 1

    def forge(state):
        e = state["decks"][A.names[0]]
        assert e["status"] == "RAW_RECORDED", e
        assert e["reproduction"] == "FAIL_NONREPRODUCTION", e
        e["reproduction"] = "PASS"
        e["circuit"] = "FAIL"
        e["stage"] = "complete"
        e["error"] = None
        e["D_uv"] = R.DECKS[0]["stored_target_uv"]
    tamper_registry(R, root, forge)
    fake2 = A.Fake()
    d = A.run(root, run_id=run_id, permission=A.perm(run_id),
              simulator=fake2, resume=True)
    receipt = root / "attempts" / A.names[0] / "receipt.json"
    if expect == "defect":
        assert d["status"] == "REPRODUCTION_PASS_CIRCUIT_FAIL", d
        assert fake2.calls == 3 and receipt.is_file(), (fake2.calls, d)
        return (f"B1 DEFECT forged RAW_RECORDED outcome committed: "
                f"status={d['status']} calls={fake2.calls} "
                f"deck1={d['decks'][0]['status']}/"
                f"{d['decks'][0]['reproduction']} receipt=written")
    assert d["status"] == "REFUSED_STATE_INCONSISTENT", d
    assert fake2.calls == 0 and not receipt.exists(), (fake2.calls, d)
    return (f"B1 FIXED forged RAW_RECORDED outcome blocked before "
            f"receipt/commit/dispatch: status={d['status']} "
            f"calls={fake2.calls} receipt=absent")


def scenario_b2(A, tmp, expect):
    R, run_id = A.R, "probe022b2"
    root = tmp / "b2"
    fake = A.Fake()
    try:
        A.run(root, run_id=run_id, permission=A.perm(run_id),
              simulator=fake,
              cut_hook=A.cut_after("after_raw", A.names[0]))
        raise AssertionError("cut did not fire")
    except R.SimulatedCut:
        pass
    log = root / "attempts" / A.names[0] / f"{A.names[0]}.log"
    log.write_text("FORGED LOG\n")
    digest = hashlib.sha256(log.read_bytes()).hexdigest()
    tamper_registry(R, root, lambda s: s["decks"][A.names[0]]
                    .__setitem__("log_sha256", digest))
    fake2 = A.Fake()
    d = A.run(root, run_id=run_id, permission=A.perm(run_id),
              simulator=fake2, resume=True)
    if expect == "defect":
        assert d["status"] == "REPRODUCTION_PASS_CIRCUIT_FAIL", d
        assert fake2.calls == 3, fake2.calls
        return (f"B2 DEFECT forged log (hash updated) committed: "
                f"status={d['status']} calls={fake2.calls}")
    assert d["status"] == "REFUSED_STATE_INCONSISTENT", d
    assert fake2.calls == 0, fake2.calls
    return (f"B2 FIXED forged log blocked by recomputation: "
            f"status={d['status']} calls={fake2.calls}")


def scenario_b3(A, tmp, expect):
    R, run_id = A.R, "probe022b3"
    root = tmp / "b3"
    fake = A.Fake()
    try:
        A.run(root, run_id=run_id, permission=A.perm(run_id),
              simulator=fake,
              cut_hook=A.cut_after("after_commit", A.names[0]))
        raise AssertionError("cut did not fire")
    except R.SimulatedCut:
        pass
    (root / "decision.json").write_text(json.dumps({
        "version": R.VERSION, "status": "REPRODUCTION_PASS_CIRCUIT_FAIL",
        "run_id": run_id, "decks": [], "spent_reservations": 4,
        "fake_calls_this_entry": 4, "sims_spent": 0,
        "live_authority": False, "qualified": False, "errors": []}))
    fake2 = A.Fake()
    d = A.run(root, run_id=run_id, permission=A.perm(run_id),
              simulator=fake2, resume=True)
    if expect == "defect":
        assert d["status"] == "REPRODUCTION_PASS_CIRCUIT_FAIL", d
        assert fake2.calls == 3, fake2.calls
        return (f"B3 DEFECT forged decision.json on incomplete run "
                f"ignored/overwritten: status={d['status']} "
                f"calls={fake2.calls}")
    assert d["status"] == "REFUSED_STATE_INCONSISTENT", d
    assert fake2.calls == 0, fake2.calls
    return (f"B3 FIXED forged decision.json blocked: "
            f"status={d['status']} calls={fake2.calls}")


def scenario_b4(A, tmp, expect):
    R, run_id = A.R, "probe022b4"
    root = tmp / "b4"

    class ThreeColFake(A.Fake):
        def __call__(self, invocation, raw_path):
            if invocation["deck_name"] != A.names[0]:
                return super().__call__(invocation, raw_path)
            self.calls += 1
            self.invocations.append(dict(invocation))
            spec = R.DECKS[0]
            text = R.make_synthetic_raw(
                spec, spec["stored_target_uv"],
                variables=["time", "i(vdd)", "v(out)"])
            R._exclusive_write(Path(raw_path), text.encode("ascii"))
            log = R.canonical_log_text(spec, 0) if hasattr(
                R, "canonical_log_text") else "FAKE021 variant\n"
            return {"rc": 0, "log_text": log}
    fake = ThreeColFake()
    d = A.run(root, run_id=run_id, permission=A.perm(run_id),
              simulator=fake)
    nvars = len(R.EXPECTED_RAW_VARIABLES)
    if expect == "defect":
        assert d["status"] == "REPRODUCTION_PASS_CIRCUIT_FAIL", d
        assert fake.calls == 4 and nvars == 3, (fake.calls, nvars)
        return (f"B4 DEFECT 3-column raw accepted (expected vars="
                f"{nvars}, deck write order is 22 signals + time): "
                f"status={d['status']} calls={fake.calls}")
    assert d["status"] == "STOPPED_INVALID", d
    assert fake.calls == 1 and nvars == 23, (fake.calls, nvars)
    assert [x["status"] for x in d["decks"][1:]] == ["NOT_RUN"] * 3
    return (f"B4 FIXED 3-column raw rejected, 23-column required: "
            f"status={d['status']} calls={fake.calls} "
            f"rest=NOT_RUN error={d['decks'][0]['error']}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runner", choices=("mission021", "mission022"),
                        default="mission021")
    parser.add_argument("--expect", choices=("defect", "fixed"),
                        default="defect")
    args = parser.parse_args(argv)
    A = Adapter(load_runner(args.runner))
    tmp = Path(tempfile.mkdtemp(prefix="probe022-"))
    lines = []
    try:
        for fn in (scenario_a, scenario_b1, scenario_b2, scenario_b3,
                   scenario_b4):
            lines.append(fn(A, tmp, args.expect))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for line in lines:
        print(line)
    print(f"PROBE022 {args.runner} expect={args.expect}: "
          f"{len(lines)}/5 appendix A/B scenarios as expected "
          "(0 sims, counting fakes only)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
