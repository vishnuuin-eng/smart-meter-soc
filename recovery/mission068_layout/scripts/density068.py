"""Windowed density Mission068: frame GDS (drawn core + dummy fill over whole
1650x200; east fill is placeholder for undrawn geometry blocks) in 165x200
columns, tall-west/east zones, and 165x100 half-height windows; core alone.
COMP/POLY/M1-M5/MT incl dummy layers. GF180 COMP max 70% (Mission039);
no POLY max found in deck (039) - reported, not gated. Geometry-estimate
blocks have unknown internal density: NOT checked here."""
import json, pathlib
import klayout.db as db
M = pathlib.Path(__file__).parent.parent
LAY = dict(COMP=[(22,0),(22,4)], POLY=[(30,0),(30,4)], M1=[(34,0),(34,4)],
           M2=[(36,0),(36,4)], M3=[(42,0),(42,4)], M4=[(46,0),(46,4)],
           M5=[(81,0),(81,4)], MT=[(53,0),(53,4)], NWELL=[(21,0)])
out = {}
for tag in ('core', 'frame'):
    ly = db.Layout(); ly.read(str(M/f'muxcgaota068_{tag}.gds'))
    top = ly.top_cells()[0]
    regs = {}
    for nm, layers in LAY.items():
        r = db.Region()
        for lay, dt in layers:
            r.insert(top.begin_shapes_rec(ly.layer(lay, dt)))
        regs[nm] = r.merged()
    if tag == 'frame':
        spans = [(f'col{i}', i*165, 0, (i+1)*165, 200) for i in range(10)]
        spans += [(f'half{i}_{s}', i*165, y0, (i+1)*165, y0+100)
                  for i in range(10) for s, y0 in (('S',0),('N',100))]
        spans += [('tall_west_0_575', 0, 0, 575, 200),
                  ('east_shelves_575_1650', 575, 0, 1650, 200),
                  ('frame_all', 0, 0, 1650, 200)]
    else:
        spans = [('core_bbox', 8, 0, 569, 200), ('tall_west_0_575', 0, 0, 575, 200)]
    wins = {}
    for nm, x0, y0, x1, y1 in spans:
        win = db.Region(db.Box(round(x0*1000), round(y0*1000),
                               round(x1*1000), round(y1*1000)))
        area = (x1-x0)*(y1-y0)
        wins[nm] = {k: round(100*(r & win).area()/1e6/area, 2)
                    for k, r in regs.items()}
    out[tag] = wins
    print(tag)
    for nm, w in wins.items(): print(' ', nm, w)
cols = [v for k, v in out['frame'].items() if k.startswith('col')]
halves = [v for k, v in out['frame'].items() if k.startswith('half')]
out['summary'] = dict(
    frame_COMP_col_range=[min(c['COMP'] for c in cols), max(c['COMP'] for c in cols)],
    frame_POLY_col_range=[min(c['POLY'] for c in cols), max(c['POLY'] for c in cols)],
    frame_COMP_half_range=[min(c['COMP'] for c in halves), max(c['COMP'] for c in halves)],
    frame_POLY_half_range=[min(c['POLY'] for c in halves), max(c['POLY'] for c in halves)],
    comp_max_rule_pct=70, comp_max_ok=all(c['COMP'] <= 70 for c in cols+halves),
    note='frame incl dummy fill; east fill placeholder, geometry blocks undrawn')
print(out['summary'])
(M/'density068.json').write_text(json.dumps(out, indent=1))
print('DENSITY068_DONE')
