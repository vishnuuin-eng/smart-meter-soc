"""Mission062 post-layout screen: OTA follower AC, schematic vs Magic RC-extracted
(flattened, extresist force-all, well-skip). Cl=3p, Vin CM 1.65, bias049 schematic.
Extracted ND1A/ND1B + ND2A/ND2B linked externally 0.01ohm (Rnf not drawn, retained)."""
import json, pathlib, subprocess, math
M = pathlib.Path(__file__).parent
NG = str(pathlib.Path.home()/"workspace/tools/ngspice/bin/ngspice")
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
SRC055 = M.parent/"mission055_layout/src/blocks049.spice"
def hdr(lib, temp):
    return (f"m062\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch=0\n"
            f".param sw_stat_global=0\n.lib {PDK}/sm141064.ngspice {lib}\n"
            f".lib {PDK}/sm141064.ngspice bjt_{lib}\n.lib {PDK}/sm141064.ngspice res_{lib}\n"
            f".options temp={temp}\n")
res = {}
for tag, lib, temp in [('tt27','typical',27), ('ss105','ss',105), ('ffm40','ff',-40)]:
    for kind in ('base', 'rc'):
        if kind == 'base':
            dut = "Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_I\n"
            inc = f".include {SRC055}\n"
        else:
            inc = f".include {SRC055}\n.include {M}/magic_rc/ota_flat_rc_sub_clean.spice\n"
            # ports: VSS VDD ND1C NA NB_CASCN ND2C OUT ND1B PB_FOLD ND2B NT ND1A G1 ND2A G2 PB_TAIL NB NO
            dut = ("Xota 0 vdd nd1c na nb_cascn nd2c out nd1b pb_fold nd2b nt nd1a inp nd2a out pb_tail nb no OTA_I055_FLAT\n"
                   "Rnf1 nd1a nd1b 0.01\nRnf2 nd2a nd2b 0.01\nRnc1 nd1c nd1a 0.01\nRnc2 nd2c nd2a 0.01\n")
        deck = hdr(lib, temp) + inc + f"""Vdd vdd 0 3.3
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049
Vin inp 0 DC 1.65 AC 1
{dut}Cl out 0 3p
.ac dec 50 10 500meg
.control
run
set filetype=ascii
wrdata {M}/raw/ota_ac_{tag}_{kind}.csv vm(out) vp(out)
.endc
.end
"""
        name = f"ota_ac_{tag}_{kind}"
        (M/f"decks/{name}.spice").write_text(deck)
        r = subprocess.run([NG, '-b', str(M/f"decks/{name}.spice")],
                           capture_output=True, text=True, timeout=600)
        (M/f"logs/{name}.log").write_text(r.stdout + r.stderr)
        try:
            rows = [list(map(float, l.split())) for l in
                    (M/f"raw/{name}.csv").read_text().splitlines() if l.strip()]
            best = None
            for row in rows:
                f, hm, hp = row[0], row[1], row[3]
                H = complex(hm*math.cos(hp), hm*math.sin(hp))
                if abs(1-H) < 1e-12: continue
                T = H/(1-H)
                if best is None or abs(abs(T)-1) < best[0]:
                    best = (abs(abs(T)-1), f, math.degrees(math.atan2(T.imag, T.real)))
            H0 = complex(rows[0][1]*math.cos(rows[0][3]), rows[0][1]*math.sin(rows[0][3]))
            gain = 20*math.log10(abs(H0/(1-H0)))
            res[name] = dict(rc=r.returncode, gain_dB=round(gain, 2),
                             ugb_MHz=round(best[1]/1e6, 3), pm_deg=round(180+best[2], 1))
        except Exception as e:
            res[name] = dict(rc=r.returncode, error=str(e))
        print(name, res[name])
json.dump(res, open(M/'postlayout_results.json', 'w'), indent=1)
print('POSTLAYOUT062_DONE')
