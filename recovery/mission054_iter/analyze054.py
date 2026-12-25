#!/usr/bin/env python3
import json,os
HERE=os.path.dirname(os.path.abspath(__file__))
R=json.load(open(f"{HERE}/results.json"))
if "ldo_screen" in R:
    print("LDO screen: tag corn psrr819 psrrmin stepErr10 stepMax stepMin settle10 dnErr10 idd")
    rows=[]
    for k,v in R["ldo_screen"].items():
        rows.append((k,v))
    # score by worst tt/ff
    tags={}
    for k,v in rows:
        tag=k.rsplit("_",1)[0]; tags.setdefault(tag,[]).append(v)
    def score(vs):
        return max(abs(v["step"]["err_10us_mV"]) for v in vs)+max(abs(v["stepdn"]["err_10us_mV"]) for v in vs)
    for tag,vs in sorted(tags.items(),key=lambda kv:score(kv[1])):
        for v in vs:
            print(f"{tag:18s} psrr819={v['psrr819_dB']:6.1f} min={v['psrr_min_dB']:6.1f} "
                  f"stepErr10={v['step']['err_10us_mV']:8.1f} max={v['step']['max']:.3f} min={v['step']['min']:.3f} "
                  f"settle10={v['step']['settle10mV_us']:6.2f}us dnErr10={v['stepdn']['err_10us_mV']:8.1f} "
                  f"idd={v['step']['idd_pre_uA']:.0f}uA")
        print()
for stage in ("ref_pvt","bg_startup","bg_ripple","drv_sc"):
    if stage in R:
        print(f"\n== {stage}")
        for k,v in R[stage].items(): print(k,json.dumps(v))
if "ref_mc" in R: print("\nref_mc summary",json.dumps(R["ref_mc"]["summary"],indent=1))
if "ldo_final" in R:
    print("\n== ldo_final")
    for k,v in R["ldo_final"].items(): print(k,json.dumps(v))
