import run045_stack as ST, run045 as S, run045_bias as RB
# rebuild variants: stack minus Rnb, minus resistors, Rnb only
scale=ST.scale
def mods(corner, rnb=True, res=True, cnb=True):
    m=[]
    if cnb: m.append(("Cnb nb_cascn 0 10.0p","Cnb nb_cascn 0 1p"))
    if res: m+=ST.bias_mods(corner)[1:-1]
    if rnb: m.append(ST.bias_mods(corner)[-1])
    return m
decks={}
for name,kw in (("stack_nornb",dict(rnb=False)),("stack_nores",dict(res=False)),("stack_rnbonly",dict(res=False,cnb=False))):
    for corner in ("ss105","ssm40","tt27"):
        S.VARIANTS[name]=dict(mods=S.both(S.IN1,S.IN2,m=14,l=1.1)+S.sw_mods(6,9),
            extra="Ccc out ncc 2p\nRcc ncc nd2c 2k",bias_mods=mods(corner,**kw),note=name,chopvdd_fix=True)
        for kind in ("psrr","ac"):
            n=f"{kind}_{name}_{corner}"; decks[n]=S.build(name,corner,kind)
bad=S.run_decks(decks); out=dict(bad=bad)
for name in ("stack_nornb","stack_nores","stack_rnbonly"):
    for corner in ("ss105","ssm40","tt27"):
        r=RB.psrr_ac(f"psrr_{name}_{corner}",f"ac_{name}_{corner}")
        out[f"{name}_{corner}"]=r; print(name,corner,r,flush=True)
S.save("results_stack2.json",out)
