# Mission063 passive compaction from Mission062 drawn geometry. Estimates labelled [E].
# MIM-B 2fF/um2: 1pF unit FuseTop 25x20=500um2 (062). Drawn pitch 31x30=930/unit.
# Compact pitch 28.5x27=769.5/unit (062 next-step). Floor=FuseTop 500/unit (+bottom M4 27x22=594 incl 1um overlap).
# Resistor ppolyf_u_1k W2: 10k unit L20; drawn resbank 50832/71=716/unit sparse.
# Compact [E]: pitch_x=W2+2.0 space=4.0, length L20+heads/contacts 6=26 =>104/unit; +20% routing/terminals =>125/unit.
# LDO divider units are 50k L100/W2 (062): compact 4.0*(100+6)*1.2=509/unit x41.
import json
banks={
 "intcaps (11u,9.5pF)":dict(units=11,drawn=36340,pf=9.5),
 "pgacaps (75u,75pF incl Cnb10)":dict(units=75,drawn=118015,pf=75),
 "resbank (71u: 30 std +41 LDO-div)":dict(units=71,drawn=50832,pf=0),
}
out={}
for k,v in banks.items():
 if v["pf"]:
  v["fusetop_floor"]=v["pf"]*500; v["bottom_plate_floor"]=v["units"]*594
  v["compact_pitch_E"]=round(v["units"]*28.5*27)
 else:
  v["compact_pitch_E"]=round(30*125+41*509); v["fusetop_floor"]=None
 v["saving_vs_drawn_E"]=v["drawn"]-v["compact_pitch_E"]; out[k]=v
# AFE ledger: drawn MOS sparse (055/058) per channel + shared; passives compact[E] / drawn
mos_ch={"OTA core055":17915,"aux chop/trim058":86087,"PGA MOS058":58346,"driver x2 058":130113,"int sw058":15052,"comp055":10329}
mos_shared={"bias049 055":4039,"ref hybrid058":21835,"LDO058":48654,"BG bgcompact057 footprint[E]":22398}
pass_ch_compact=out["intcaps (11u,9.5pF)"]["compact_pitch_E"]+out["pgacaps (75u,75pF incl Cnb10)"]["compact_pitch_E"]
pass_ch_drawn=36340+118015
res_compact=out["resbank (71u: 30 std +41 LDO-div)"]["compact_pitch_E"]; res_drawn=50832
# resbank mixes per-ch (PGA/ref) and shared (LDO div/Rnb): split approx 30 std per ch? std units incl shared Rz/Rnb; keep whole bank once, label.
for nch in (1,3):
 drawn=nch*(sum(mos_ch.values())+pass_ch_drawn)+sum(mos_shared.values())+res_drawn
 compact_pass=nch*(sum(mos_ch.values())+pass_ch_compact)+sum(mos_shared.values())+res_compact
 out[f"AFE_{nch}ch"]={"drawn_sparse_total":drawn,"mos_drawn+passive_compact_E":compact_pass,
  "vs_330k_keepout_drawn":drawn-330000,"vs_330k_keepout_compactE":compact_pass-330000}
out["perOTA"]={"core_drawn":17915,"restated_keepout":18700,"core_margin":18700-17915,
 "core+aux_drawn":17915+86087,"core+aux+Cnb10p_compactE":17915+86087+10*769.5}
print(json.dumps(out,indent=1))
json.dump(out,open(__file__.replace(".py",".json"),"w"),indent=1)
