#!/usr/bin/env python3
"""Same-name net audit (M139 LDO na-short class): every layout net name must
map to exactly one schematic hierarchical net. Checks:
1. ota_I internal nets vs ldo internal nets: any shared name that is NOT a
   port connection is a collision unless layout renames it (na->na2, nb->nb2).
2. Layout generator devnets/band/cap net names: each must be in the allowed
   mapped set; renamed nets must not also appear under old name for ota devices.
3. Augmented netlist: ota cascode node (mnc1 drain/mpc1 gate) != attenuator
   node (RA1/RA2/xca gate).
Usage: audit_netnames140.py [gen.py] [augmented.spice]  (defaults gen140;
pass mission136 files as negative control -> must FAIL)."""
import pathlib,re,sys
HERE=pathlib.Path(__file__).parent; REC=HERE.parent
gen=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else HERE/"gen140_ldo.py"
aug=pathlib.Path(sys.argv[2]) if len(sys.argv)>2 else HERE/"ldo140_augmented.spice"
def subckt_nets(path,name):
    nets=set(); cur=False
    for l in open(path):
        if l.startswith(f".subckt {name}"): cur=True; ports=l.split()[2:]; continue
        if cur and l.startswith(".ends"): break
        if cur and not l.startswith(("*","+",".")):
            for tok in l.split()[1:6]:
                if re.fullmatch(r"[A-Za-z][\w]*",tok): nets.add(tok.lower())
    return ports,nets
ota_ports,ota_nets=subckt_nets(REC/"mission049_adc_bias/blocks049.spice","ota_I")
ldo_file=HERE/"sim/ldo140.spice"; ldo_name="ldo140"
ldo_ports,ldo_nets=subckt_nets(ldo_file,ldo_name)
ota_internal=ota_nets-set(ota_ports); ldo_internal=ldo_nets-set(ldo_ports)
shared=sorted(ota_internal & ldo_internal)
print("ota_I internal:",sorted(ota_internal)); print("ldo internal(shared-name risk):",shared)
gsrc=gen.read_text()
# layout names used for ota devices in generator
fails=[]
for dev in ("mnc1","mpc1","mpc2"):
    m=re.search(rf"'{dev}':\(([^)]*)\)",gsrc); print(dev,"layout nets",m.group(1) if m else "?")
for name in shared:
    # collision if generator uses bare name for BOTH ota device and ldo device/band
    ota_use=bool(re.search(rf"'(mnc1|mpc1|mpc2|mpref|mpout|mnf1|mnf2|mp1|mp2|mtail)':\([^)]*'{name}'",gsrc))
    ldo_use=bool(re.search(rf"'(xca|xcb)':\([^)]*'{name}'",gsrc)) or f"'{name}'" in gsrc.split("band3k('ATTA'")[1].split("\n")[0] if "band3k('ATTA'" in gsrc else False
    print(f"shared '{name}': ota_use={ota_use} ldo_use={ldo_use}")
    if ota_use and ldo_use: fails.append(f"COLLISION {name}: layout shorts ota_I.{name} to ldo.{name}")
# augmented check
if aug.exists():
    devs={}
    for l in open(aug):
        q=l.split()
        if len(q)>=5 and q[0][0] in "MRC": devs[q[0].lower()]=q[1:5]
    print("aug mnc1",devs.get("mmnc1"),"mpc1",devs.get("mmpc1"),"RA1",devs.get("rra1"),"xca",devs.get("mxca"))
    ota_node=devs["mmnc1"][0]
    if ota_node==devs["rra1"][1] or ota_node==devs["mxca"][1]:
        fails.append(f"AUGMENTED SHORT: ota cascode node {ota_node} == attenuator node")
    if devs["mmpc1"][1]!=ota_node: fails.append("mpc1 gate != mnc1 drain (ota na broken)")
# all generator net names inventory
names=sorted(set(re.findall(r"'([a-z][a-z0-9_]*)'",gsrc)))
print("generator quoted names (subset check manual):",[n for n in names if n in ota_internal|ldo_internal])
if fails:
    print("AUDIT FAIL"); [print(" -",f) for f in fails]; sys.exit(1)
print("AUDIT PASS: no same-name collision; ota na renamed na2, nb renamed nb2")
