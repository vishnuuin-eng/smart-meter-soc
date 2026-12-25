"""Windowed density: frame GDS in 165x200um columns + west/east halves,
COMP/POLY/M1-M5/MT incl dummy layers. Global cov in info067.json."""
import json, pathlib
import klayout.db as db
M = pathlib.Path(__file__).parent.parent
LAY = dict(COMP=[(22,0),(22,4)], POLY=[(30,0),(30,4)], M1=[(34,0),(34,4)],
           M2=[(36,0),(36,4)], M3=[(42,0),(42,4)], M4=[(46,0),(46,4)],
           M5=[(81,0),(81,4)], MT=[(53,0),(53,4)], NWELL=[(21,0)])
out = {}
for tag in ('core', 'frame'):
    ly = db.Layout(); ly.read(str(M/f'muxcgaota067_{tag}.gds'))
    top = ly.top_cells()[0]
    regs = {}
    for nm, layers in LAY.items():
        r = db.Region()
        for lay, dt in layers:
            li = ly.layer(lay, dt)
            r.insert(top.begin_shapes_rec(li))
        regs[nm] = r.merged()
    wins = {}
    if tag == 'frame':
        spans = [(f'col{i}', i*165, (i+1)*165) for i in range(10)]
        spans += [('west_drawn_0_687', 0, 687), ('east_reserved_687_1650', 687, 1650),
                  ('frame_all', 0, 1650)]
    else:
        spans = [('core_bbox', 8, 687)]
    for nm, x0, x1 in spans:
        win = db.Region(db.Box(round(x0*1000), 0, round(x1*1000), 200000))
        area = (x1-x0)*200
        wins[nm] = {k: round(100*(r & win).area()/1e6/area, 2) for k, r in regs.items()}
    out[tag] = wins
    print(tag)
    for nm, w in wins.items(): print(' ', nm, w)
(M/'density067.json').write_text(json.dumps(out, indent=1))
print('DENSITY067_DONE')
