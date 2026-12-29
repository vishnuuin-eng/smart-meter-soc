"""Mission132a POR sim: schematic anchor vs PEX-est [E lumped caps].
DC trips: caps are DC-inert, anchor==pexest expected (labelled).
Tran ramp shows cap effect on assert timing/delta."""
import json, pathlib, subprocess
M=pathlib.Path(__file__).parent; SIM=M/'sim'; SIM.mkdir(exist_ok=True)
NG=str(pathlib.Path.home()/'workspace/tools/ngspice42/usr/bin/ngspice')
REC=M.parent.parent
CORNERS={'tt27':('typical','res_typical',27),'ss105':('ss','res_ss',105),
         'ffm40':('ff','res_ff',-40)}
PEXCAPS=[('xpor.db',80),('xpor.da',50),('xpor.tail',60),('xpor.hysn',80),
         ('xbo.db',80),('xbo.da',50),('xbo.tail',60),('xbo.hysn',80),
         ('xbo.vdiv',60),('por_out',100),('bo_valid',100),
         ('vref',50),('nt1',50)]  # fF [E] from layout wire lengths ~0.2fF/um
def deck(name,corner,variant,body,analysis,wr):
    lib,res,temp=CORNERS[corner]
    lines=[name,
     '.include /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice',
     '.param fnoicor=0','.param sw_stat_mismatch=0','.param sw_stat_global=0',
     f'.lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice {lib}',
     f'.lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice {res}',
     f'.options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6',
     f'.include {REC}/mission091_bg_por/src/por091.spice',
     f'.include {REC}/mission093_bg/src/brownout093.spice',
     'Xpor vdd 0 vref nt1 por_out por091_cmp',
     'Xbo vdd 0 vref bo_valid brownout093']
    if variant=='pexest':
        for i,(n,cf) in enumerate(PEXCAPS):
            lines.append(f'Cpex{i} {n} 0 {cf}f')
    lines+=body+['.control',analysis,
     'set filetype=ascii',f'wrdata {SIM}/{name}.csv {wr}','.endc','.end']
    p=SIM/f'{name}.spice'; p.write_text('\n'.join(lines)+'\n')
    r=subprocess.run([NG,'-b',str(p)],capture_output=True,text=True,timeout=600)
    (SIM/f'{name}.log').write_text(r.stdout+r.stderr)
    rows=[]
    for ln in (SIM/f'{name}.csv').read_text().splitlines():
        v=[float(x) for x in ln.split()]
        if len(v)>=4: rows.append((v[0],v[1],v[3]))  # x, y1, y2
    return rows
def crossing(rows,idx,thr=1.65):
    for (x0,*a),(x1,*b) in zip(rows,rows[1:]):
        y0,y1=a[idx],b[idx]
        if (y0-thr)*(y1-thr)<=0 and y0!=y1:
            return x0+(x1-x0)*(thr-y0)/(y1-y0)
    return None
res={}
for corner in CORNERS:
  for variant in ('anchor','pexest'):
    k=f'{corner}_{variant}'; d={}
    # POR: nt1 down (delta up, assert) / nt1 up (deassert)
    rows=deck(f'por_dn_{k}',corner,variant,
      ['Vdd vdd 0 3.3','Vref vref 0 1.216','Vnt1 nt1 0 1.216'],
      'dc Vnt1 1.216 0.3 -0.002','v(por_out) v(bo_valid)')
    nt=crossing(rows,0); d['por_assert_delta_mV']=round((1.216-nt)*1000,1) if nt else None
    rows=deck(f'por_up_{k}',corner,variant,
      ['Vdd vdd 0 3.3','Vref vref 0 1.216','Vnt1 nt1 0 0.3'],
      'dc Vnt1 0.3 1.216 0.002','v(por_out) v(bo_valid)')
    nt=crossing(rows,0); d['por_deassert_delta_mV']=round((1.216-nt)*1000,1) if nt else None
    if d['por_assert_delta_mV'] and d['por_deassert_delta_mV']:
        d['por_hyst_mV']=round(d['por_assert_delta_mV']-d['por_deassert_delta_mV'],1)
    # BO: vdd up/down, crossing bo_valid=vdd/2 via transformed rows
    for tag,dc in [('up','dc Vdd 2.5 3.6 0.002'),('dn','dc Vdd 3.6 2.5 -0.002')]:
        rows=deck(f'bo_{tag}_{k}',corner,variant,
          ['Vdd vdd 0 2.5','Vref vref 0 1.216','Vnt1 nt1 0 0.71'],
          dc,'v(bo_valid) v(por_out)')
        rows2=[(x,y-x/2,z) for x,y,z in rows]
        d[f'bo_trip_{tag}_V']=round(crossing(rows2,0,0.0),4) if crossing(rows2,0,0.0) else None
    if d.get('bo_trip_up_V') and d.get('bo_trip_dn_V'):
        d['bo_hyst_mV']=round((d['bo_trip_up_V']-d['bo_trip_dn_V'])*1000,1)
    # Idd op
    rows=deck(f'op_{k}',corner,variant,
      ['Vdd vdd 0 3.3','Vref vref 0 1.216','Vnt1 nt1 0 0.71'],
      'op','v(por_out) v(bo_valid)')
    # i(vdd) via print in log: redo with dc single point wrdata i
    rows=deck(f'idd_{k}',corner,variant,
      ['Vdd vdd 0 3.3','Vref vref 0 1.216','Vnt1 nt1 0 0.71'],
      'dc Vdd 3.3 3.3 0.1','i(Vdd) v(por_out)')
    d['idd_uA']=round(-rows[0][1]*1e6,3) if rows else None
    d['por_out_op_V']=round(rows[0][2],3) if rows else None
    res[k]=d; print(k,d)
# Tran ramp tt27: nt1 1.216->0.5 in 200us, vdd ramp 2.5->3.6 in 200us (separate)
for variant in ('anchor','pexest'):
    rows=deck(f'tran_por_tt27_{variant}','tt27',variant,
      ['Vdd vdd 0 3.3','Vref vref 0 1.216',
       'Vnt1 nt1 0 PWL(0 1.216 200u 0.5 300u 0.5)'],
      'tran 0.5u 300u','v(por_out) v(nt1)')
    t=crossing(rows,0); nt1=1.216-0.716*(t/200e-6) if t and t<200e-6 else None
    res[f'tran_por_{variant}']={'assert_us':round(t*1e6,2) if t else None,
        'delta_at_assert_mV':round((1.216-nt1)*1000,1) if nt1 else None}
    rows=deck(f'tran_bo_tt27_{variant}','tt27',variant,
      ['Vdd vdd 0 PWL(0 2.5 200u 3.6 300u 3.6)','Vref vref 0 1.216',
       'Vnt1 nt1 0 0.71'],
      'tran 0.5u 300u','v(bo_valid) v(vdd)')
    rows2=[(x,y-z/2,z) for x,y,z in rows]
    t=crossing(rows2,0,0.0)
    res[f'tran_bo_{variant}']={'assert_us':round(t*1e6,2) if t else None,
        'vdd_at_assert_V':round(2.5+1.1*(t/200e-6),4) if t and t<200e-6 else None}
    print(variant,res[f'tran_por_{variant}'],res[f'tran_bo_{variant}'])
res['_pex_caps_fF_E']=dict(PEXCAPS)
res['_ref_091_093']={'por_trip_delta_mV':'239-458','por_hyst_mV':'25-30',
  'bo_trip_up_V':'3.024-3.036','bo_trip_dn_V':'2.882-2.922','bo_hyst_mV':'102-155'}
(SIM/'results132.json').write_text(json.dumps(res,indent=1))
print('SIM132_DONE')
