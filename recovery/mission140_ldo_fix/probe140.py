#!/usr/bin/env python3
"""Mission140 probe: audit + anchor + PEX140 PSRR ss-40/tt27 + startup tt27.
Rerunnable: python3 probe140.py (uses sim/run140.py decks machinery)."""
import pathlib,subprocess,sys
HERE=pathlib.Path(__file__).parent
sys.path.insert(0,str(HERE/"sim"))
print(subprocess.run([sys.executable,str(HERE/"audit_netnames140.py")],
                     capture_output=True,text=True).stdout.splitlines()[-1])
import run140
for name,cond,var,kw in [("probe_anchor_tt27","tt27","anchor",{}),
                         ("probe_pex_ss-40","ss-40","pex",{}),
                         ("probe_pex_tt27","tt27","pex",{}),
                         ("probe_start_tt27","tt27","pex",dict(iload=0.0001,kind="start"))]:
    print(run140.run((name,cond,var,kw)))
