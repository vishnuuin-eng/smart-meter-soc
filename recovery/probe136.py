import json,pathlib
b=pathlib.Path(__file__).parent
bg=json.loads((b/'mission136_bg_shrink/info136_bg.json').read_text())
ld=json.loads((b/'mission136_ldo_shrink/info136_ldo.json').read_text())
print('BG area',bg.get('area_um2'),'LDO area',ld.get('area_um2'))
assert bg['area_um2']==713763 and ld['area_um2']==121657
print('probe136 PASS drawn total',1716773-86629-127698)
