import klayout.db as db, os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"inspect158.py")).read().split('print("\\n===')[0].split("for k,(gds,sp) in BLOCKS.items():")[0])
# flatten each block, report M4/M5 shape bboxes in east strip / north strip
for k,(gds,sp) in BLOCKS.items():
    ly=db.Layout(); ly.read(gds); top=ly.top_cell(); bb=top.bbox()
    flat=ly.create_cell("FLAT_"+k)
    flat.insert(db.CellInstArray(top.cell_index(),db.Trans()))
    flat.flatten(-1,True)
    print(k,"bbox",[bb.left/1000,bb.bottom/1000,bb.right/1000,bb.top/1000])
    for L in (46,81):
        li=ly.layer(L,0); sh=[]
        for s in flat.shapes(li):
            b=s.bbox(); sh.append((b.left/1000,b.bottom/1000,b.right/1000,b.top/1000))
        # east strip: shapes intersecting x>right-22, excluding tall thin trunks (w<1,h>20) and full-width rails
        east=[s for s in sh if s[2]>bb.right/1000-22 and not (s[2]-s[0]<1 and s[3]-s[1]>20)]
        north=[s for s in sh if s[3]>bb.top/1000-22 and not (s[3]-s[1]<1 and s[2]-s[0]>20)]
        print(f" L{L} total{len(sh)} eaststrip_nontrunk{len(east)} northstrip_nonrail{len(north)}")
        for s in sorted(east)[:15]: print("   E",[round(v,2) for v in s])
        for s in sorted(north)[:15]: print("   N",[round(v,2) for v in s])
