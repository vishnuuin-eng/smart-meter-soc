"""Mission134B ADC channel tile: INT1|INT2|COMP flattened side-by-side
(signal flow), adjacent guard rings coincident (shared strip,
dx = prev_gx1-1.2-next_gx0), nets prefixed per block except shared
vdd/vss. Augmented netlist = union of block augmented netlists with
same prefixing. No device change."""
import klayout.db as db, pathlib, json, re
M = pathlib.Path(__file__).parent; B = M.parent
blocks = [('i1', B/'int1/int1_134.gds', B/'int1/int1_134_augmented.spice'),
          ('i2', B/'int2/int2_134.gds', B/'int2/int2_134_augmented.spice'),
          ('cp', B/'comp/comp134.gds', B/'comp/comp134_augmented.spice')]
ly = db.Layout(); ly.dbu = 0.001
tile = ly.create_cell('ADC134_TILE')
x_cursor = 0.0; placements = []
for tag, gds, _ in blocks:
    src = db.Layout(); src.read(str(gds)); c = src.top_cell()
    bb = c.bbox(); gx0, gx1 = 0.8, bb.right/1000 - 0.4
    dx = 0.0 if not placements else x_cursor - 1.2 - gx0
    placements.append(dict(block=tag, dx_um=round(dx,2),
                           w_um=round(bb.width()/1000,1), h_um=round(bb.height()/1000,1)))
    x_cursor = dx + gx1
    for li in src.layer_indexes():
        info = src.get_info(li); dst = ly.layer(info.layer, info.datatype)
        for s in c.shapes(li):
            if s.is_box():
                b = s.box
                tile.shapes(dst).insert(db.Box(b.left+round(dx*1000), b.bottom,
                                               b.right+round(dx*1000), b.top))
            elif s.is_text():
                name = s.text_string
                if name not in ('VDD','VSS'): name = f'{tag.upper()}_{name}'
                p = s.text_trans.disp
                tile.shapes(dst).insert(db.Text(name, db.Trans(
                    db.Vector(p.x+round(dx*1000), p.y))))
            else:
                raise SystemExit(f'unhandled shape {s}')
# shared VDD: M5 strap over the tile + M4 risers/VIA4 to each block's
# vdd spine trunk (vss already common through coincident guard rings)
vdd_cx = [194.08, placements[1]['dx_um']+137.42, placements[2]['dx_um']+162.0]
def box(layer,x,y,w,h):
    tile.shapes(ly.layer(*layer)).insert(db.Box(round(x*1000),round(y*1000),
                                                round((x+w)*1000),round((y+h)*1000)))
box((81,0), vdd_cx[0]-0.6, 183.8, vdd_cx[-1]-vdd_cx[0]+1.2, 1.2)  # M5 strap
for cx in vdd_cx:
    box((46,0), cx-0.19, 150.0, 0.38, 35.0)                        # M4 riser
    box((41,0), cx-0.13, 184.27, 0.26, 0.26)                     # VIA4
ly.write(str(M/'adc134_tile.gds'))
bb = tile.bbox()
info = dict(placements=placements, bbox_um=[bb.left/1000,bb.bottom/1000,bb.right/1000,bb.top/1000],
            w_um=round(bb.width()/1000,1), h_um=round(bb.height()/1000,1),
            area_um2=round(bb.width()/1000*bb.height()/1000))
(M/'info_tile134.json').write_text(json.dumps(info,indent=1))
print(info)
# augmented netlist union
ports, lines = [], []
for tag, _, spice in blocks:
    for ln in spice.read_text().splitlines():
        if ln.startswith('.subckt'):
            for p in ln.split()[2:]:
                q = p if p in ('vdd','vss') else f'{tag}_{p}'
                if q not in ports: ports.append(q)
        elif ln and ln[0] in 'MRC' and not ln.startswith('*'):
            t = ln.split()
            # device name + node tokens until model/value: prefix known nets
            # nodes are tokens[1:5] for M/R, [1:3] for C
            nn = {'C':2,'R':3,'M':4}[t[0][0]]
            t[0] = f'{t[0]}_{tag}'
            for i in range(1, nn+1):
                if t[i] not in ('vdd','vss'): t[i] = f'{tag}_{t[i]}'
            lines.append(' '.join(t))
out = ['* Mission134B ADC tile augmented (i1/i2/cp prefixed, vdd/vss shared)',
       '.subckt ADC134_TILE ' + ' '.join(ports)] + lines + ['.ends ADC134_TILE']
(M/'adc134_tile_augmented.spice').write_text('\n'.join(out)+'\n')
print('ports', len(ports), 'devices', len(lines))
