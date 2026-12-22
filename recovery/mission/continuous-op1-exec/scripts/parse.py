import json,re
txt=open("logs/op1_tt_t27_v33.log").read()
devs={}
cur=None
for line in txt.splitlines():
    m=re.match(r'\s*device\s+(.*)',line)
    if m:
        cur=m.group(1).split()
        for d in cur: devs[d]={}
        continue
    m=re.match(r'\s*(\w+)\s+(.*\S)\s*$',line)
    if cur and m and len(m.group(2).split())==len(cur):
        vals=m.group(2).split()
        for d,v in zip(cur,vals):
            try: devs[d][m.group(1)]=float(v)
            except: devs[d][m.group(1)]=v
print(len(devs))
for d in sorted(devs):
    x=devs[d]
    print(d, x.get('model'), 'w',x.get('w'),'l',x.get('l'),'m',x.get('m'),
          'id',x.get('id'),'vgs',x.get('vgs'),'vds',x.get('vds'),'vth',x.get('vth'),'vdsat',x.get('vdsat'),'gm',x.get('gm'),'gds',x.get('gds'))
json.dump(devs,open("/tmp/op1_devs.json","w"),indent=1)
# node print
for line in txt.splitlines():
    if '=' in line and ('v(' in line or 'i(' in line): print(line.strip())
