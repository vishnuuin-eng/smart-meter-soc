"""Mission033: clean029 finger arrays, contact-DRC-fixed generator.

Rules extracted from GF180MCU KLayout DRC deck (gf180mcuD, rule_decks/contact.rb etc):
 CO.1  contact edge length EXACTLY 0.22um (edges.without_length(0.22)) -> 220x220nm only
 CO.2a contact spacing >=0.25 (CO.2b >=0.28 in 4x4+ arrays)
 CO.3  poly2 overlap of poly contact >=0.07 ; CO.4 COMP overlap of comp contact >=0.07
 CO.6  metal1 overlap of contact >=0.005 ; CO.6a EOL (<0.34 lines) >=0.06 ; CO.6b adjacent >=0.06
 CO.7  COMP contact to poly2 >=0.15 ; CO.8 poly2 contact to COMP >=0.17
 CO.10 no contact on gate over COMP ; CO.11 no contact on field oxide
 geom  vertex grid 0.005um (ongrid) -- NOT 0.02: mission032 snapped 0.39->0.40, 0.61->0.60
       turning 0.22 contacts into 0.20/0.24 -> CO.1 mass violations. All coords here integer nm,
       multiples of 5nm, contacts drawn exact 220x220.
 DF.13_MV/DF.14_MV (dualgate=MV devices): Nwell/substrate tap within 15um of every active comp
 DF.3a_MV comp space >=0.36 ; DF.4c_MV nwell overlap PCOMP >=0.6 ; DF.4d_MV nwell overlap NCOMP >=0.16
 DV.6/DV.7 dualgate enclose comp >=0.24, no partial overlap (substrate tap exempt)
 DV.8 dualgate enclose poly2 >=0.4 ; M1.1/M1.2a width/space >=0.23 ; PL.4_MV poly endcap >=0.22

Round 1: exact contacts + CO.8 gate-contact lift only (no taps) - isolates contact fix.
Round 2: + continuous tap strip per array (ntap in nwell for PMOS, ptap for NMOS).
Layers GF180: COMP22 Nwell21 Poly30 Nplus32 Pplus31 Contact33 Metal1 34 Dualgate55.
NOT full OTA, NOT LVS - cell-array backend + foundry DRC evidence only.
"""
import argparse, json, pathlib
import klayout.db as db

M = pathlib.Path(__file__).parent
ap = argparse.ArgumentParser(); ap.add_argument('--round', type=int, default=2)
R = ap.parse_args().round

ly = db.Layout(); ly.dbu = 0.001
L = {n: ly.layer(*v) for n, v in dict(COMP=(22,0), NWELL=(21,0), POLY=(30,0),
     NPLUS=(32,0), PPLUS=(31,0), CONT=(33,0), M1=(34,0), DUAL=(55,0)).items()}

def box(c, layer, x, y, w, h):
    """x,y,w,h in um; must be multiples of 0.005 (asserted, no silent snapping)."""
    for v in (x, y, w, h):
        assert abs(v*200 - round(v*200)) < 1e-6, f'off 5nm grid: {v}'
    c.shapes(L[layer]).insert(db.Box(round(x*1000), round(y*1000),
                                      round((x+w)*1000), round((y+h)*1000)))
def contact(c, cx, cy):
    box(c, 'CONT', cx-0.11, cy-0.11, 0.22, 0.22)  # CO.1 exact

def finger_array(name, fingers, Lg, pmos):
    c = ly.create_cell(name); pitch = Lg + 2.6; W = 10.0
    aw = (len(fingers)-1)*pitch + Lg + 2.0        # comp extent width
    taps = (R >= 2)
    if pmos:
        box(c, 'NWELL', -2, -4.2 if taps else -2, aw+4, (16.2 if taps else W+4))
        box(c, 'PPLUS', -1, -1, aw+2, W+2)
    else:
        box(c, 'NPLUS', -1, -1, aw+2, W+2)
    # dualgate: enclose comp>=0.24 (DV.6), poly>=0.4 (DV.8); PMOS also covers ntap,
    # NMOS ptap is substrate tap (exempt) and stays outside dualgate.
    dy0 = -3.6 if (taps and pmos) else -1.0
    box(c, 'DUAL', -1, dy0, aw+2, 11.4-dy0)
    if taps:
        # tap strip: comp y -3.2..-2.2 (gap 2.2 to finger comp, DF.3a_MV ok;
        # worst active-to-tap distance 10-(-2.2)=12.2 < 15 DF.13/14_MV)
        box(c, 'COMP', 0, -3.2, aw, 1.0)
        box(c, 'NPLUS' if pmos else 'PPLUS', -0.4, -3.6, aw+0.8, 1.8)
        box(c, 'M1', 0, -3.05, aw, 0.7)
        x = 1.0
        while x < aw - 0.5:
            contact(c, x, -2.7); x += 4.0
    for i in range(len(fingers)):
        fx = i*pitch
        box(c, 'COMP', fx, 0, Lg+2.0, W)
        box(c, 'POLY', fx+1.0, -0.6, Lg, W+1.2)
        for cy in (1.0, 4.9, 8.8):                # S/D contacts, spacing >> CO.2a
            contact(c, fx+0.5, cy)                # comp enc 0.39, poly gap 0.39 (CO.4/CO.7)
            contact(c, fx+Lg+1.5, cy)
        box(c, 'M1', fx+0.25, 0.4, 0.5, W-0.8)    # M1 enc of contact 0.14 (CO.6/6b)
        box(c, 'M1', fx+Lg+1.25, 0.4, 0.5, W-0.8)
        contact(c, fx+1.0+Lg/2, W+0.36)           # gate contact y 10.25..10.47:
                                                  # CO.8 gap to comp 0.25>=0.17, CO.3 poly enc 0.13
        box(c, 'M1', fx+0.8, W+0.1, Lg+0.4, 0.5)  # gate pad, M1 enc >=0.13, gap to S/D strap 0.5
    return c, aw

top = ly.create_cell('OTA_CLEAN029_CELLS')
groups = [('INP_ABBA', 30, 2, True), ('FOLD_AB', 24, 8, False), ('NCASC_AB', 10, 4, False),
          ('PMIR_AB', 14, 2, True), ('PCASC_AB', 50, 4, True), ('TAIL', 10, 2, True)]
info = {}; y = 5.0
for name, nf, Lg, pmos in groups:
    c, aw = finger_array(name, list(range(nf)), Lg, pmos)
    top.insert(db.CellInstArray(c.cell_index(), db.Trans(db.Vector(0, round(y*1000)))))
    info[name] = dict(fingers=nf, L=Lg, pmos=pmos, w_um=round(aw,1), y=y)
    y += 24.0
out = M / f'ota_clean029_cells_r{R}.gds'
ly.write(str(out))
info['round'] = R; info['top_h_um'] = y
(M / f'gds_info_r{R}.json').write_text(json.dumps(info, indent=1))
print(out, json.dumps(info))
