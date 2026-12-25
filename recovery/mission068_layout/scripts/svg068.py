"""No-fill SVG screenshot of drawn core GDS (shape bboxes by layer) +
east shelf zone outline. Core GDS contains no dummy fill by construction."""
import pathlib
import klayout.db as db
M = pathlib.Path(__file__).parent.parent
ly = db.Layout(); ly.read(str(M/'muxcgaota068_core.gds'))
top = ly.top_cells()[0]
COL = {(22,0):('#7ab648',0.55),(21,0):('#b0d8a0',0.35),(30,0):('#d04040',0.7),
       (34,0):('#4060c0',0.5),(36,0):('#20a0a0',0.5),(42,0):('#a060c0',0.5),
       (46,0):('#e08020',0.55),(81,0):('#c0a000',0.6),(75,0):('#ff80c0',0.65)}
SC, H = 0.85, 200
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{1650*SC:.0f}" height="{H*SC+40:.0f}" '
       f'font-family="monospace" font-size="10">',
       '<rect x="0" y="0" width="100%" height="100%" fill="white"/>',
       '<text x="4" y="14" font-size="12">Mission068 drawn core NO FILL: SW x8-158, '
       'CAP18 x167-432, OTA x440-569 (139um tall, tall-west zone); east x575-1650 '
       'two-shelf geometry zone (undrawn, see layout068_floorplan.svg)</text>']
for (lay, dt), (col, op) in COL.items():
    li = ly.layer(lay, dt)
    for sh in top.begin_shapes_rec(li):
        b = sh.shape().bbox()
        if b.empty(): continue
        x, y = b.left/1000*SC, (H-b.top/1000)*SC+20
        w, h = max(b.width()/1000*SC, 0.4), max(b.height()/1000*SC, 0.4)
        svg.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
                   f'fill="{col}" fill-opacity="{op}"/>')
for x0, y0, x1, y1, lab in [(575,104,1648,198,'E_N shelf h94 geometry'),
                            (575,2,1648,96,'E_S shelf h94 geometry'),
                            (166,116,430,174,'W_N_cap bin'), (8,145,158,174,'W_N_sw bin')]:
    svg.append(f'<rect x="{x0*SC:.0f}" y="{(H-y1)*SC+20:.0f}" width="{(x1-x0)*SC:.0f}" '
               f'height="{(y1-y0)*SC:.0f}" fill="none" stroke="#a03030" stroke-dasharray="6 3"/>')
    svg.append(f'<text x="{x0*SC+4:.0f}" y="{(H-y1)*SC+34:.0f}">{lab}</text>')
svg.append('</svg>')
(M/'layout068_core.svg').write_text("\n".join(svg))
print('SVG068_DONE', len(svg))
