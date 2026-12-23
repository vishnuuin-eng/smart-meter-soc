#!/usr/bin/env python3
"""MISSION012 AFE fit ledger update: Option C 1650x275 (011) restated with
explicit Cnb + PGA sub-rows and mission012 chopper-core measurement.
No new area credit: sub-rows are INSIDE existing rows (no double count).
Inputs: 009 ledger nominal, 011 placement margins, layout model.json."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
METER = HERE.parents[2]
led009 = json.loads((METER/"recovery/smrecovery009/physical/ledger.json")
                    .read_text())["ledgers"]["nominal"]
rows = {r["id"]: r for r in led009["rows"]}
chop = json.loads((HERE/"evidence/layout/model.json").read_text())
chop_k = chop["bbox_area_um2"]/1000.0

# Option C frame (011)
keepout, usable, reserve = 453.75, 420.75, 408.375
subtotal = led009["subtotal_kum2"]            # 317.509
routing = led009["routing_guard_kum2"]        # 79.377 (25%)
pga_mos, pga_mim = 16.0, 27.0                # [E] 009/010/011

def margins(pga):
    total = subtotal + routing + pga
    return dict(pga_k=pga, total_k=round(total, 3),
                keepout_margin_k=round(keepout-total, 3),
                usable_margin_k=round(usable-total, 3),
                reserve90_margin_k=round(reserve-total, 3))

out = dict(
  frame=dict(strip_um=[1650, 275], keepout_k=keepout, usable_k=usable,
             reserve90_k=reserve),
  nominal_rows_k={k: v["area_kum2"] for k, v in rows.items()},
  subtotal_k=subtotal, routing_guard_k=routing,
  optionC=dict(pga0=margins(0.0), pga1_mosCl=margins(pga_mos),
               pga1_mimCl=margins(pga_mim), pga3_mosCl=margins(3*pga_mos)),
  sub_rows_inside_existing=dict(
    cnb=dict(parent_row="decap", parent_k=rows["decap"]["area_kum2"],
             cnb="2pF REG noise-result cap [M requirement, 009/010]; "
                 "drawn area [U] inside decap row, not additive, "
                 "not deletable; locality is its function (010)"),
    pga=dict(parent_row="adder (not in 009 subtotal)", mosCl_k=pga_mos,
             mimCl_k=pga_mim,
             basis="OTA ~4.5 + Cs/Cf 6.25 + Cl MOS ~4.4 + sw/route ~1 "
                   "[E 009]; Cl MIM => 27k [E]; routing inside estimate, "
                   "25% on top would double-count ~4k (010)"),
    chopper_core=dict(parent_row="switches", parent_k=rows["switches"]["area_kum2"],
                      per_ch_k=round(chop_k, 3), x3_k=round(3*chop_k, 3),
                      label="[M] drawn bbox mission012 (DRC/LVS per report)",
                      remainder_k=round(rows["switches"]["area_kum2"]-3*chop_k, 3),
                      remainder_basis="level shifters/drivers/bootstrap/"
                                      "charge-inj comp still undesigned [U/E]")),
  unproven_geometry_k=dict(
    bandgap_U=rows["bandgap"]["area_kum2"], comp_U=rows["comp"]["area_kum2"],
    switches_remainder_E=round(rows["switches"]["area_kum2"]-3*chop_k, 3)),
  verdict="Option C + PGA1 (MOS-Cl) usable margin +7.864k (1.9%), "
          "reserve-90% -4.511k FAIL (011, unchanged arithmetically); "
          "PGA1 MIM-Cl usable -3.136k FAIL. No closure claim.")
out["unproven_geometry_k"]["total"] = round(
    sum(out["unproven_geometry_k"].values()), 3)
(HERE/"evidence/afe_ledger.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
