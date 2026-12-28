"""Analytic PEX estimate + density check for Mission119 DACs.
No foundry PEX deck in open GF180MCU PDK (checked lvs deck: no
parasitic extraction option). Routing lengths are exact from the
generator (M2 stubs, M3 buses, M4 trunks); capacitance coefficients
are ASSUMED typical 180nm min-width line values incl. fringe:
M2 0.18, M3 0.16, M4 0.14 fF/um. Labelled estimate, not signoff.
Density: merged layer area / cell bbox area from actual GDS.
"""
import json, pathlib
import klayout.db as db
M = pathlib.Path(__file__).parent
info = json.loads((M/'info119_dac.json').read_text())
COEF = dict(stub=0.18, bus=0.16, trunk=0.14)  # fF/um, assumed
out = {}
for cell_key, cell_name in [('const', 'BG119_DAC_CONST'),
                            ('ptat', 'BG119_DAC_PTAT')]:
    nets = {}
    for n, r in info[cell_key]['route_um'].items():
        cap = (r['stub_um']*COEF['stub'] + r['bus_um']*COEF['bus']
               + r['trunk_um']*COEF['trunk'])
        nets[n] = dict(stub_um=r['stub_um'], bus_um=r['bus_um'],
                       trunk_um=r['trunk_um'], cap_fF=round(cap, 1))
    out[cell_key] = dict(nets=nets,
                         total_cap_fF=round(sum(v['cap_fF'] for v in nets.values()), 1))
ly = db.Layout(); ly.read(str(M/'bg119_dac.gds'))
names = {(22,0):'COMP',(21,0):'NWELL',(30,0):'POLY',(32,0):'NPLUS',
         (31,0):'PPLUS',(34,0):'M1',(36,0):'M2',(42,0):'M3',(46,0):'M4'}
for cell_key, cell_name in [('const', 'BG119_DAC_CONST'),
                            ('ptat', 'BG119_DAC_PTAT')]:
    c = ly.cell(cell_name); bb = c.bbox()
    area = bb.width()/1000 * bb.height()/1000
    dens = {}
    for li in ly.layer_indexes():
        gi = ly.get_info(li); key = (gi.layer, gi.datatype)
        if key not in names:
            continue
        reg = db.Region(c.begin_shapes_rec(li))
        reg.merge()
        dens[names[key]] = round(reg.area()/1e6/area*100, 2)  # %
    out[cell_key]['density_pct'] = dens
    out[cell_key]['bbox_area_um2'] = round(area)
(M/'pex119.json').write_text(json.dumps(out, indent=1))
for k, v in out.items():
    print(k, 'total routing cap fF', v['total_cap_fF'], 'density%', v['density_pct'])
    sens = ['gp','vr','gpd','gpc','vref','pg','vbc','gn','nbc','na','nb']
    print(' sensitive', {n: v['nets'][n]['cap_fF'] for n in sens if n in v['nets']})
