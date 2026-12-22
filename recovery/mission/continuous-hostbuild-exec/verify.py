"""Verify host-build cap1 arithmetic from build.log. NO rebuild."""
import json, re, sys, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
log = open("build.log").read()
assert "BUILD_STATUS=0" in log and log.count("compile ") >= 3
objs = {}
for name in ("authz", "audit", "keychange"):
    blk = log.split(f"llvm-size -A {name}.o ==")[1].split(f"\nsize {name}")[0]
    sec = {"text": 0, "rodata": 0, "data": 0, "bss": 0}
    for line in blk.splitlines():
        m = re.match(r"\.(text|rodata|data|bss)(\.\S*)?\s+(\d+)\s", line)
        if m:
            sec[m.group(1)] += int(m.group(3))
    sec["imem"] = sec["text"] + sec["rodata"] + sec["data"]
    objs[name] = sec
tot = {k: sum(o[k] for o in objs.values()) for k in
       ("text", "rodata", "data", "bss", "imem")}
elf_blk = log.split("llvm-size -A hostbuild.elf ==")[1]
elf = {m.group(1): int(m.group(2)) for m in
       re.finditer(r"\.(text|rodata|bss)\s+(\d+)\s", elf_blk)}
elf_imem = elf["text"] + elf["rodata"]
stack = {m.group(1): int(m.group(2)) for m in
         re.finditer(r"\.c:\d+:(\w+)\t(\d+)\tstatic", log)}
res = json.load(open("results.json"))
assert res["per_object"] == objs, (res["per_object"], objs)
assert res["total_per_object"] == tot
assert res["linked_elf"]["imem"] == elf_imem
assert res["reserve_B"] == 1666 and res["fw_bytes"] == 14718
assert res["headroom_per_object_B"] == 1666 - tot["imem"]
assert res["headroom_linked_B"] == 1666 - elf_imem
assert res["fw_after_per_object_B"] == 14718 + tot["imem"]
assert res["stack_max_B"] == max(stack.values())
assert os.path.getsize("hostbuild.map") > 0
led = json.load(open("ledger.json"))
assert led["cap"] == 1 and led["spent"] == 1
print("VERIFY PASS", json.dumps({"objs": objs, "total": tot,
      "elf_imem": elf_imem, "stack_max": max(stack.values())}))
