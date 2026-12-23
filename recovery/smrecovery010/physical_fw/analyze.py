#!/usr/bin/env python3
"""SM-RECOVERY-010 physical+firmware: offline geometry + ELF symbol
analysis + HEX clean-checkout verification. No target compile
(cap-2 reserved), no EDA, no push. Reads smrecovery009 ledger and
existing fw/soc_fw.elf/.bin artifacts only."""
import csv, hashlib, json, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
METER = HERE.parents[2]                      # project/meter
R009 = METER / "recovery/smrecovery009"
EV = HERE / "evidence"; EV.mkdir(exist_ok=True)

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

# ---------- 1. AFE floorplan alternatives (offline geometry) ----------
ledger = json.loads((R009 / "physical/ledger.json").read_text())
scen = {k: ledger["ledgers"][k] for k in ("low", "nominal", "high")}
PGA_K = 16.0      # k um2/ch [E] smrecovery009 analog report (incl ~1k routing)
PGA_K_MIM = 27.0  # if Cl is MIM [E]
W = 1650.0; GUARD = 20.0  # 10+10 um [P] from 009

def strip(h, total):
    keep, usable = W*h/1000, W*(h-GUARD)/1000
    return dict(h_um=h, keepout_k=keep, usable_k=usable,
                reserve90_k=0.9*keep, total_k=total,
                margin_keepout_k=keep-total, margin_usable_k=usable-total,
                margin_reserve_k=0.9*keep-total,
                area_bound_width_um=total*1000/(h-GUARD))

alts = []
for name, h in [("A_1650x200", 200), ("B_1650x250", 250), ("C_1650x275", 275)]:
    for sname, s in scen.items():
        for npga in (0, 1, 3):
            tot = s["total_kum2"] + npga*PGA_K
            r = strip(h, tot); r.update(alt=name, scenario=sname, pga=npga)
            alts.append(r)

nom = scen["nominal"]; sub, rout = nom["subtotal_kum2"], nom["routing_guard_kum2"]
rows = {r["id"]: r["area_kum2"] for r in nom["rows"]}
shared = rows["bandgap"] + rows["bias"] + rows["decap"]          # 110
# D two-region: south keeps channels (+bias in D1), shared moved north/east.
# Routing fraction applied to each region (same 25% nominal) -> total unchanged
# before inter-region penalty sensitivity.
two_region = []
for name, moved in [("D1_move_bandgap+decap", rows["bandgap"]+rows["decap"]),
                    ("D2_move_all_shared", shared),
                    ("D0_move_bandgap_only", rows["bandgap"]),
                    ("Dneg_move_bias+decap_only", rows["bias"]+rows["decap"])]:
    south = (sub-moved)*1.25; sec = moved*1.25
    for npga in (0, 1, 3):
        two_region.append(dict(alt=name, moved_subtotal_k=moved, pga=npga,
            south_total_k=south+npga*PGA_K, secondary_k=sec,
            secondary_w_at_250h_um=sec*1000/250, secondary_w_at_200h_um=sec*1000/200,
            south_margin_keepout_k=330-(south+npga*PGA_K),
            south_margin_usable_k=297-(south+npga*PGA_K),
            total_k=south+sec+npga*PGA_K))
# E folded / F shared-bias inside A: bounded savings
folded = dict(
    int1_h_um=156, usable_h_um=180, sliver_h_um=24,
    sliver_area_k=24*3*154/1000,
    two_row_int1_h_um=2*156+GUARD,
    area_bound_width_um=nom["total_kum2"]*1000/180,
    shelf_blocks_width_um=1910.54, shelf_with_routing_um=2356.52,
    max_packing_recovery_vs_shelf_um=2356.52-nom["total_kum2"]*1000/180)
shared_bias = [dict(bias_row_k=rows["bias"], frac_removed=f,
                    saving_k=rows["bias"]*f*1.25,
                    total_k=nom["total_kum2"]-rows["bias"]*f*1.25)
               for f in (0.25, 0.5, 1.0)]
# shelf width vs strip height (abstract blocks area/h + fixed Int1 + seps)
shelf = []
for h in (200, 250, 275):
    uh = h-GUARD; abstract = (sub-rows["int1"])*1000/uh
    blocks = abstract + 3*154 + 17*5
    shelf.append(dict(h_um=h, usable_h_um=uh, blocks_shelf_um=blocks,
        routing_rect_um=rout*1000/uh, shelf_total_um=blocks+rout*1000/uh,
        int1_height_waste_k=(uh-156)*3*154/1000,
        area_bound_width_um=nom["total_kum2"]*1000/uh))
heights = dict(
    keepout_parity_h_um=nom["total_kum2"]*1000/W,
    usable_parity_gross_h_um=nom["total_kum2"]*1000/W+GUARD,
    reserve90_parity_h_um=nom["total_kum2"]*1000/(0.9*W),
    usable_parity_pga1_h_um=(nom["total_kum2"]+PGA_K)*1000/W+GUARD,
    reserve90_pga1_h_um=(nom["total_kum2"]+PGA_K)*1000/(0.9*W),
    usable_parity_pga3_h_um=(nom["total_kum2"]+3*PGA_K)*1000/W+GUARD,
    reserve90_pga3_h_um=(nom["total_kum2"]+3*PGA_K)*1000/(0.9*W))

with open(EV/"afe_alternatives.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(alts[0])); w.writeheader(); w.writerows(alts)
with open(EV/"afe_two_region.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(two_region[0])); w.writeheader(); w.writerows(two_region)

# ---------- 2. Firmware resident analysis from existing ELF ----------
nm = subprocess.run(["/usr/lib/llvm-23/bin/llvm-nm", "--print-size",
                     str(METER/"fw/soc_fw.elf")], capture_output=True, text=True)
syms = {}
for line in nm.stdout.splitlines():
    p = line.split()
    if len(p) == 4: syms[p[3]] = dict(addr=int(p[0],16), size=int(p[1],16), type=p[2])
text_size = 14718
text_sym_sum = sum(s["size"] for s in syms.values() if s["type"] in "tT")
clusters = {
 "crypto_all": ["dlms_cipher","dlms_decipher","gcm_ctr","gcm_tag","ghash_mul",
   "ghash_data","dlms_aes128_encrypt","dlms_aes128_expand","suite0_iv_aad","make_j0"],
 "get_cluster": ["get_one","process_get","desc_len"],
 "get_plus_build2_retained": ["build2"],
 "boot_init_gross": ["boot_init","read_prov"],
 "sec_rng": ["sec_rng"],
 "never_move_hot": ["service_dlms","metrology_window_isr","main"],
 "overlay_infra_resident": ["overlay_run","set_hook","aare_hook","blk_hook"],
 "flash_pf_resident": ["flash_read","flash_program","flash_erase","wait_ready",
   "write_enable","cmd_addr","spi_xfer","pf_crc16"],
}
cl = {k: dict(members=v, gross_B=sum(syms[m]["size"] for m in v)) for k, v in clusters.items()}
top = sorted(((s["size"], n) for n, s in syms.items() if s["type"] in "tT"), reverse=True)[:25]
with open(EV/"fw_symbols.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["symbol","addr","size_B","type"])
    for n, s in sorted(syms.items(), key=lambda kv: -kv[1]["size"]):
        w.writerow([n, hex(s["addr"]), s["size"], s["type"]])
overlay_imgs = {p.name: dict(img_B=p.stat().st_size, payload_B=p.stat().st_size-16,
                spare_B=1152-(p.stat().st_size-16))
                for p in sorted((METER/"fw").glob("overlay_*.img"))}
fw = dict(elf_sha256=sha(METER/"fw/soc_fw.elf"), bin_sha256=sha(METER/"fw/soc_fw.bin"),
    bin_B=(METER/"fw/soc_fw.bin").stat().st_size, text_B=text_size,
    text_symbol_sum_B=text_sym_sum, unattributed_B=text_size-text_sym_sum,
    gate_max_B=14745, margin_today_B=14745-text_size,
    authz_host_estimate_B=838, shortfall_B=text_size+838-14745,
    clusters=cl, top25=top, overlay_imgs=overlay_imgs,
    hook_precedent_B={n: syms[n]["size"] for n in
                      ("set_hook","aare_hook","blk_hook","overlay_run")})

# ---------- 3. HEX defect clean-checkout verification ----------
hexfiles = ["fw/imem_image.py","fw/make_imem_hex.py","fw/pack_boot_image.py",
            "fw/build_soc_fw.sh","fw/soc_fw.bin","tb/soc_fw.hex"]
clean = dict(files={f: sha(METER/f) for f in hexfiles})
with tempfile.TemporaryDirectory(prefix="sm010_clean_") as td:
    td = Path(td)
    for f in hexfiles + ["recovery/smrecovery009/fw/test_imem_image.py",
                         "recovery/smrecovery009/fw/original/soc_fw.hex"]:
        d = td/f; d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(METER/f, d)
    clean["copied"] = sorted(str(p.relative_to(td)) for p in td.rglob("*") if p.is_file())
    r = subprocess.run([sys.executable, "recovery/smrecovery009/fw/test_imem_image.py", "-v"],
                       cwd=td, capture_output=True, text=True)
    clean["unittest_rc"] = r.returncode
    clean["unittest_tail"] = (r.stderr or r.stdout).strip().splitlines()[-4:]
    (EV/"clean_unittest.log").write_text(r.stdout + r.stderr)
    r = subprocess.run([sys.executable, "fw/make_imem_hex.py", "fw/soc_fw.bin", "regen.hex"],
                       cwd=td, capture_output=True, text=True)
    clean["make_hex_rc"] = r.returncode; clean["make_hex_out"] = r.stdout.strip()
    clean["regen_hex_sha256"] = sha(td/"regen.hex")
    clean["regen_matches_tb_soc_fw_hex"] = clean["regen_hex_sha256"] == clean["files"]["tb/soc_fw.hex"]
    words = [int(x,16) for x in (td/"regen.hex").read_text().split()]
    clean["words"] = len(words); clean["pad_words_all_nop"] = all(w==0x13 for w in words[3680:])
    clean["tail_word_3679"] = hex(words[3679])
    r = subprocess.run([sys.executable, "fw/pack_boot_image.py", "fw/soc_fw.bin",
                        "--seq","7","--slot","B","-o","slot_b.bin"],
                       cwd=td, capture_output=True, text=True)
    clean["pack_rc"] = r.returncode; clean["pack_out"] = r.stdout.strip()
    slot = (td/"slot_b.bin").read_bytes()
    clean["pack_len_B"] = len(slot); clean["pack_tail"] = slot[-4:].hex()
    build = (td/"fw/build_soc_fw.sh").read_text()
    clean["build_uses_make_imem_hex"] = "make_imem_hex.py" in build
    clean["build_has_inline_nop_pad"] = "13 00 00 00" in build.replace(
        "# SM-RECOVERY-009: padding lives","") and "python3 -" in build
clean["verdict_retire_child_defect"] = bool(
    clean["unittest_rc"]==0 and clean["regen_matches_tb_soc_fw_hex"]
    and clean["pad_words_all_nop"] and clean["pack_rc"]==0
    and clean["build_uses_make_imem_hex"] and not clean["build_has_inline_nop_pad"])
clean["not_done"] = ("full target FW rebuild via build_soc_fw.sh NOT run "
                     "(cap-2 reserved); hex regenerated from existing soc_fw.bin only")

out = dict(afe=dict(alternatives=alts, two_region=two_region, folded=folded,
                    shared_bias=shared_bias, shelf=shelf, heights=heights,
                    nominal_total_k=nom["total_kum2"], pga_k_per_ch=PGA_K,
                    pga_k_mim_cl=PGA_K_MIM),
           fw=fw, hex_clean=clean)
(EV/"results.json").write_text(json.dumps(out, indent=1))
print(json.dumps(dict(heights=heights, shelf=shelf, clusters=cl,
    text_sym_sum=text_sym_sum, clean_verdict=clean["verdict_retire_child_defect"],
    unittest=clean["unittest_tail"], regen_match=clean["regen_matches_tb_soc_fw_hex"],
    pack=clean["pack_out"]), indent=1))
for r in alts:
    if r["scenario"]=="nominal":
        print(r["alt"], "pga",r["pga"], "tot",round(r["total_k"],1),
              "mKeep",round(r["margin_keepout_k"],1),
              "mUsable",round(r["margin_usable_k"],1),
              "mRes",round(r["margin_reserve_k"],1))
for r in two_region: print(r["alt"],"pga",r["pga"],"south",round(r["south_total_k"],1),
    "sec",round(r["secondary_k"],1),"mUsable",round(r["south_margin_usable_k"],1))
