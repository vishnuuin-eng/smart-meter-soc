#!/usr/bin/env python3
from foundry_pack_check import check, redaction_scan, PACK, ANNEX

def test_all_checks_pass():
    out = check()
    failed = [n for n, v in out["checks"].items() if not v["pass"]]
    assert out["all_pass"] and not failed, failed
    assert out["n_checks"] >= 25

def test_public_safe_false_private_only():
    for p in (PACK, ANNEX):
        s = redaction_scan(p.read_text())
        assert s["public_safe"] is False and s["forbidden_hits"] == []
        assert len(s["amber_present"]) >= 6

def test_redaction_catches_leaks():
    s = redaction_scan("mail a@b.com repo smart-meter-soc DLMS")
    assert s["emails"] and s["forbidden_hits"] and not s["public_safe"]

def test_no_stale_or_invented_recipient():
    t = PACK.read_text()
    for stale in ("78.8", "3.38", "×5.3"):
        assert stale not in t
    assert t.count("OWNER_FILL") >= 10 and "NOT SENT" in t

def test_owner_fill_listed():
    out = check()
    assert out["owner_fill_pack"] and out["sent"] is False
    assert out["live_spend"] == {"ngspice": 0, "mc": 0, "behavioural": 0}

if __name__ == "__main__":
    for n, f in sorted(list(globals().items())):
        if n.startswith("test_"): f(); print("PASS", n)
    print("ALL_PASS")
