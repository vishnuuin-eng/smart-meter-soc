import json,pathlib
b=pathlib.Path(__file__).parent
for p in ["aux/info119_aux.json","dac/info119_dac.json","notchbuf/info119_notchbuf.json","REPORT.md","LAYOUT_AGENT_PLAN.md"]:
    assert (b/p).exists(), p
print("PROBE119 PASS")
