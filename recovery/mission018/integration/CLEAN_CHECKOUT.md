# Mission018 clean-checkout transcript (commands)
Inputs pinned: mission018 + frozen mission017 + autonomy016/circuit (replay inputs; retrieval: smart-meter-soc / ai-analog-engineer-research recovery/mission017, recovery/autonomy016 at e8570ff/c248abe ancestry). 0 GF180 sims.
```
cp -r mission018 mission017 autonomy016 /tmp/m018clean/recovery/
find /tmp/m018clean -name __pycache__ -type d -exec rm -rf {} +
cd /tmp/m018clean/recovery
PYTHONPATH=$PWD/mission018/controller python3 mission018/controller/resume_probe.py   # PASS 7 scenarios
python3 mission018/controller/test_recovery_controller018.py   # 29/29 OK
PYTHONPATH=$PWD/mission018/controller python3 mission017/controller/test_recovery_controller.py  # 51/51 OK
python3 mission018/replay/test_replay018.py    # 8/8
python3 mission018/adapter/test_gf180_adapter.py  # 8/8
python3 mission018/integration/test_integration018.py  # 3/3 OK
```
Failing-first: PYTHONPATH=mission017/controller python3 mission018/controller/resume_probe.py -> exit 1, B dispatched (evidence in controller/evidence/).
