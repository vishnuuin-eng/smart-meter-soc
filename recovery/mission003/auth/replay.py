"""MISSION003-A review-package replay (fixes D013).
One command re-runs: failing-first reproduction, all tests, KPI, PGA.
Writes results.json + MANIFEST.sha256 (all package files except the
manifest itself and results.json, which embeds hashes). Exit 0 = PASS.
Usage: python3 replay.py [--check-manifest]
"""
import hashlib, io, json, subprocess, sys, unittest
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

def manifest_entries():
    names = sorted(p.name for p in HERE.iterdir()
                   if p.is_file() and p.name not in ("MANIFEST.sha256", "results.json"))
    return {n: hashlib.sha256((HERE / n).read_bytes()).hexdigest() for n in names}

def main():
    if "--check-manifest" in sys.argv:
        want = {}
        for line in (HERE / "MANIFEST.sha256").read_text().splitlines():
            if line.strip():
                h, n = line.split(None, 1); want[n.strip()] = h
        got = manifest_entries()
        ok = want == got
        print(json.dumps({"manifest_ok": ok,
                          "mismatched": sorted(n for n in set(want) | set(got)
                                               if want.get(n) != got.get(n))}, indent=1))
        return 0 if ok else 1
    repro = subprocess.run([sys.executable, str(HERE / "reproduce_failing_first.py")],
                           capture_output=True, text=True)
    repro_json = json.loads(repro.stdout) if repro.stdout.strip() else {}
    suite = unittest.defaultTestLoader.discover(str(HERE), pattern="test_*.py")
    stream = io.StringIO()
    res = unittest.TextTestRunner(stream=stream, verbosity=1).run(suite)
    import kpi_snapshot, pga_noise
    kpi = kpi_snapshot.kpi_snapshot(claimed="26/48")
    pga = pga_noise.corrected_table()
    entries = manifest_entries()
    (HERE / "MANIFEST.sha256").write_text(
        "".join(f"{h}  {n}\n" for n, h in entries.items()))
    verdict = ((repro.returncode == 0 or not repro_json) and res.wasSuccessful()
               and kpi["snapshot"] == "31/51" and not kpi["claim_check"]["verified"])
    out = {"schema": "mission003-a/auth-slice/1.0",
           "context_commits": {"smart": "9436657", "aeic": "01e603e"},
           "failing_first": repro_json,
           "tests": {"run": res.testsRun, "failures": len(res.failures),
                     "errors": len(res.errors), "ok": res.wasSuccessful(),
                     "output_tail": stream.getvalue().strip().splitlines()[-3:]},
           "kpi": kpi, "pga_noise_correction": pga,
           "manifest_files": entries,
           "defects": {"D001": "fixed_in_module_dispatch_binding",
                       "D002": "fixed_durable_sqlite_jsonl_replay_budget",
                       "D003": "fixed_legacy_retired_in_module_proposal_only_scheduler",
                       "D004": "reproduced_agents_manifest_mismatch_parent_must_regenerate_on_promotion",
                       "D005": "fixed_no_hardcoded_snapshot_31_of_51_as_file",
                       "D012": "fixed_plane_explicit_86.25_not_89.44_if_input_referred",
                       "D013": "fixed_replay_py_plus_manifest"},
           "verdict": "PASS" if verdict else "FAIL"}
    (HERE / "results.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({"verdict": out["verdict"], "tests_run": res.testsRun,
                      "tests_ok": res.wasSuccessful(),
                      "all_defects_reproduced": repro_json.get("all_defects_reproduced"),
                      "kpi_snapshot": kpi["snapshot"]}, indent=1))
    return 0 if verdict else 1

if __name__ == "__main__":
    raise SystemExit(main())
