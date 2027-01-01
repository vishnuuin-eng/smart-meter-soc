#!/usr/bin/env python3
"""Port alignment: schematic top ports := layout label set (136).
Internal routed nets labelled in layout (VREF/VCM/PHI*/PB*/CH*/AVDD_AFE...)
become ports; unlabelled block pins (PGA chn/chp, COMP nb, LDO gc/gp/...)
become internal nets. No net renamed, no rail/mapping decision."""
import klayout.db as db, os, collections
HERE=os.path.dirname(os.path.abspath(__file__)); REC=os.path.join(HERE,"..")
ly=db.Layout(); ly.read(f"{HERE}/analog163_base.gds"); top=ly.top_cell()
labels=set()
for li in range(ly.layers()):
    if ly.get_info(li).datatype==10:
        for sh in top.shapes(li):
            if sh.is_text(): labels.add(sh.text_string)
sp=open(f"{REC}/mission160_analog_eco/analog160_augmented.spice").read()
lines=sp.splitlines()
old_ports=lines[1].split()[2:]
ports=sorted(labels)
lines[0]="* Mission163 analog assembly augmented, ports aligned to layout labels (assumptions in REPORT)"
lines[1]=".subckt ANALOG163 "+" ".join(ports)
out="\n".join(lines).replace(".ends ANALOG160",".ends ANALOG163")+"\n"
open(f"{HERE}/analog163_augmented.spice","w").write(out)
print("old ports",len(old_ports),"aligned ports",len(ports))
print("added (labelled internal nets)",sorted(labels-set(old_ports)))
print("removed (unlabelled block pins -> internal)",sorted(set(old_ports)-labels))
