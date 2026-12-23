#!/usr/bin/env python3
"""MISSION012 offline FW analysis: symbol attribution of the cap-1 build
vs baseline ELF + code-size recovery options. No compiles (cap spent).
Inputs: evidence/fw_build/{soc_fw.elf,ledger.json}, baseline fw/soc_fw.elf.
Stub/net allowances from 010 precedent [M hooks -> E net]."""
import json, subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
METER = HERE.parents[2]
NM = "/usr/lib/llvm-23/bin/llvm-nm"

def syms(elf):
    r = subprocess.run([NM, "--print-size", str(elf)],
                       capture_output=True, text=True, check=True)
    d = {}
    for line in r.stdout.splitlines():
        q = line.split()
        if len(q) == 4:
            d[q[3]] = dict(size=int(q[1], 16), type=q[2])
    return d

base = syms(METER / "fw/soc_fw.elf")
integ = syms(HERE / "evidence/fw_build/soc_fw.elf")
ledger = json.loads((HERE / "evidence/fw_build/ledger.json").read_text())
S = ledger["sizes"]

def cluster(names, src=integ):
    return {n: src[n]["size"] for n in names if n in src}

AUTHZ = ["authz_decide","authz_channel_allowed","authz_is_mutating",
         "authz_mutation_trace_ok","audit_init","audit_ready","audit_reserve",
         "audit_commit","audit_note_denied","audit_denied_count",
         "audit_head_slot","counter_fresh_check","keychange_init",
         "keychange_begin","keychange_commit"]
GET = ["get_one", "process_get", "desc_len"]
CRYPTO = ["decipher","cipher","gcm_ctr","gcm_tag","ghash_mul","aes_enc",
          "ghash_data","suite0","make_j0","aes_expand"]
# discover actual names for GET/crypto members (010 names may differ)
def find(substrs):
    return {k: v["size"] for k, v in integ.items()
            if any(s in k for s in substrs) and v["type"] in "Tt"}

out = dict(sizes=S,
           authz_symbols=cluster(AUTHZ),
           authz_sum_B=sum(cluster(AUTHZ).values()),
           k_cmds_B=integ.get("k_cmds", {}).get("size"),
           sec_provision_B=integ.get("sec_provision", {}).get("size"),
           get_cluster=find(["get_one", "process_get", "desc_len"]),
           crypto_cluster=find(["decipher","cipher","gcm_","ghash","aes128",
                                "suite0","make_j0"]),
           boot_init_B=integ.get("boot_init", {}).get("size"),
           read_prov_B=integ.get("read_prov", {}).get("size"),
           sec_rng_B=integ.get("sec_rng", {}).get("size"),
           keychange_subset=cluster(["keychange_init","keychange_begin",
                                     "keychange_commit"]))
for k in ("get_cluster", "crypto_cluster"):
    out[k + "_gross_B"] = sum(out[k].values())
# text-section attribution of delta: T/t symbols + rodata symbols (r/R)
delta_text = sum(v["size"] - base.get(k, {"size": 0})["size"]
                 for k, v in integ.items() if v["type"] in "TtRr")
removed_text = sum(v["size"] for k, v in base.items()
                   if k not in integ and v["type"] in "TtRr")
out["delta_text_symbols_B"] = delta_text - removed_text
out["delta_bin_B"] = S["delta_B"]
out["delta_unattributed_B"] = S["delta_B"] - out["delta_text_symbols_B"]
out["bss_growth_B"] = 1852 - 1796
# authz-only delta estimate: subtract sec_provision root (its deps
# read_prov/sec_rng already resident in baseline [M]) -- subtraction,
# NOT a build [E]
out["authz_only_delta_est_B"] = S["delta_B"] - out["sec_provision_B"]
out["authz_only_gate_margin_est_B"] = 14745 - (S["baseline_B"] +
                                               out["authz_only_delta_est_B"])
need = -S["integrated_gate_margin_B"]
out["recovery_needed_to_gate_B"] = need
# options: gross [M symbols] -> net [E] with 010 stub precedent 70-140 B
def opt(name, gross, stub=(70, 140), note=""):
    return dict(option=name, gross_B=gross,
                net_est_B=[gross - stub[1], gross - stub[0]],
                clears_gate_alone=bool(gross - stub[1] >= need), note=note)
out["options"] = [
    opt("GET cluster -> overlay (010 rec.)", out["get_cluster_gross_B"],
        note="2-3 phases <=1152B window; fail-closed if absent"),
    opt("sec_provision -> overlay (factory-only)", out["sec_provision_B"],
        stub=(70, 122), note="hook precedent 70-122; once/factory path"),
    opt("crypto cluster -> overlay", out["crypto_cluster_gross_B"],
        note="DEFER: CRC-only overlay authenticity (010)"),
    opt("keychange subset -> overlay",
        sum(out["keychange_subset"].values()),
        note="rare path; authz/audit stay resident"),
    opt("GET + sec_provision combined",
        out["get_cluster_gross_B"] + out["sec_provision_B"],
        stub=(140, 262), note="two stub sets"),
    opt("boot tail -> overlay", out["boot_init_B"] or 0,
        note="gross only; movable fraction [U] (010: est 600-1150 net)"),
]
(HERE / "evidence/fw_build/analysis.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
