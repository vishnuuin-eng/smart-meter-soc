"""Post-layout spot sim: CGA gain-8 amp-phase AC + step settle, schematic
(augmented) vs Magic RC-extracted. Clocks static amp phase (az off, amp on,
g8 on, pq on, selI on). vinI AC/step, vcm=1.65, Cl1p out, Cadc2p adc-vcm,
bias049 schematic. Corners tt27/ss105."""
import json, pathlib, subprocess, math, re
M = pathlib.Path(__file__).parent.parent
NG = str(pathlib.Path.home()/"workspace/tools/ngspice/bin/ngspice")
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
SRC055 = M.parent/"mission055_layout/src/blocks049.spice"
def hdr(lib, temp):
    return (f"m068\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch=0\n"
            f".param sw_stat_global=0\n.lib {PDK}/sm141064.ngspice {lib}\n"
            f".lib {PDK}/sm141064.ngspice bjt_{lib}\n.lib {PDK}/sm141064.ngspice res_{lib}\n"
            f".lib {PDK}/sm141064.ngspice mimcap_{lib}\n.options temp={temp}\n")
# port -> external node / voltage source handling
FIXED = dict(vdd='vdd', vss='0', vcm='vcm', pb_tail='pb_tail', pb_fold='pb_fold',
             nb_cascn='nb_cascn', vinI='vinI', vinV='vcm', vinN='vcm',
             selI='vdd', selI_b='0', selV='0', selV_b='vdd', selN='0', selN_b='vdd',
             az='0', az_b='vdd', amp='vdd', amp_b='0', g8='vdd', g8b='0',
             pq='vdd', pq_b='0', smp='0', smp_b='vdd')
def dut_line(subckt, ports):
    nodes = []
    for p in ports:
        key = p.lower()
        # extracted ports uppercase; map case-insensitively, keep vinI case
        found = None
        for k, v in FIXED.items():
            if k.lower() == key: found = v
        nodes.append(found if found else key + '_x')
    return f"Xdut {' '.join(nodes)} {subckt}\n"
# schematic ports
sch = (M/'muxcgaota068_schem_augmented.spice').read_text()
sch_ports = re.search(r'\.subckt MUXCGAOTA068 (.+)', sch).group(1).split()
rc_txt = (M/'magic_rc/muxcgaota068_rc.spice').read_text()
m = re.search(r'\.subckt (\S+)((?:[^\n]|\n\+[^\n]*)+)', rc_txt)
rc_name, rc_ports = m.group(1), m.group(2).replace('\n+', ' ').split()
print('rc subckt', rc_name, rc_ports)
res = {}
for tag, lib, temp in [('tt27','typical',27), ('ss105','ss',105)]:
    for kind in ('schem', 'rc'):
        if kind == 'schem':
            # ngspice form of MIM caps: X.. cap_mim_2f0fF c_length/c_width
            sch_sim = re.sub(r'^C(\d+) (\S+) (\S+) cap_mim_2f0fF l=(\S+) w=(\S+)$',
                             r'XC\1 \2 \3 cap_mim_2f0_m4m5_noshield c_length=\4 c_width=\5',
                             sch, flags=re.M)
            (M/'decks/schem_sim.spice').write_text(sch_sim)
            inc = f".include {SRC055}\n.include {M}/decks/schem_sim.spice\n"
            dut = dut_line('MUXCGAOTA068', sch_ports)
        else:
            rc_sim = rc_txt.replace(' **FLOATING','')
            (M/'decks/rc_sim.spice').write_text(rc_sim)
            inc = f".include {SRC055}\n.include {M}/decks/rc_sim.spice\n"
            dut = dut_line(rc_name, rc_ports)
        for mode in ('ac', 'tran'):
            name = f"cga_{tag}_{kind}_{mode}"
            if mode == 'ac':
                src = "VinI vinI 0 DC 1.65 AC 1\n"
                ana = (f".ac dec 50 10 500meg\n.control\nrun\nset filetype=ascii\n"
                       f"wrdata {M}/raw/{name}.csv vm(out_x) vp(out_x)\n.endc\n")
            else:
                src = "VinI vinI 0 PWL(0 1.65 100n 1.65 101n 1.66 900n 1.66)\n"
                ana = (f".tran 1n 900n\n.control\nrun\nset filetype=ascii\n"
                       f"wrdata {M}/raw/{name}.csv v(out_x)\n.endc\n")
            deck = hdr(lib, temp) + inc + f"""Vdd vdd 0 3.3
Vcm vcm 0 1.65
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049
{src}{dut}Cl out_x 0 1p
Cadc adc_x vcm 2p
Rfb out_x inn_x 100meg
.ic v(inn_x)=1.65 v(cinl_x)=1.65 v(cinbr_x)=1.65 v(out_x)=1.65 v(adc_x)=1.65
{ana}.end
"""
            (M/f"decks/{name}.spice").write_text(deck)
            r = subprocess.run([NG, '-b', str(M/f"decks/{name}.spice")],
                               capture_output=True, text=True, timeout=600)
            (M/f"logs/{name}.log").write_text(r.stdout + r.stderr)
            try:
                rows = [list(map(float, l.split())) for l in
                        (M/f"raw/{name}.csv").read_text().splitlines() if l.strip()]
                if mode == 'ac':
                    g0 = max(row[1] for row in rows)
                    fpk = max(rows, key=lambda row: row[1])[0]
                    f3 = next((row[0] for row in rows if row[0] > fpk and row[1] < g0/math.sqrt(2)), None)
                    res[name] = dict(rc=r.returncode, gain_dB=round(20*math.log10(g0),2),
                                     gain_lin=round(g0,3), f_peak_kHz=round(fpk/1e3,1),
                                     f3dB_kHz=round(f3/1e3,1) if f3 else None)
                else:
                    vfin = rows[-1][1]
                    # settle to within 100uV of final after step at 101ns
                    tset = None
                    for row in rows:
                        if row[0] > 101e-9 and abs(row[1]-vfin) < 100e-6:
                            tset = row[0]; break
                    # verify stays
                    if tset and any(abs(row[1]-vfin) >= 100e-6 for row in rows if row[0] > tset):
                        tset = None
                    v295 = min(rows, key=lambda row: abs(row[0]-396e-9))[1]
                    res[name] = dict(rc=r.returncode, vout_final_V=round(vfin,5),
                                     err_mV_at_295ns_vs_ideal=round((v295-1.57)*1000,2),
                                     step_mV=round((vfin-rows[0][1])*1000,2),
                                     settle100uV_ns=round((tset-101e-9)*1e9,1) if tset else None)
            except Exception as e:
                res[name] = dict(rc=r.returncode, error=str(e))
            print(name, res[name])
json.dump(res, open(M/'postlayout_results.json','w'), indent=1)
print('POSTLAYOUT068_DONE')
