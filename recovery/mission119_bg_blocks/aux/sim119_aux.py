"""Mission119 AUX post-layout sim sanity (ngspice, GF180 typical, 27C).

Deck built from bg119_aux_augmented.spice (as-laid devices; MOS as
subckt instances, resistors as plain R with augmented ohms, MIM caps
as plain C at 2fF/um2 of plate area). Two runs: schematic-only and
+PEX lumped wire caps (pex_caps.spice). Stimulus: vdd ramp 0->3.3V
10us, chop ch/chb toggling 100kHz, gsin1/2 = 0.65/0.75V via 10k,
snd1/2 10k to 1.65V, ssc1/2 1pF to vss, pg 100k to vss, vbc 1uA
load, nb 1pF. Checks startup sequence (st high -> stb low -> seed
charge nt1/nt2/vref -> sdet trips -> st low/stb high), pg clamp,
vbc bias device, supply current. AUX alone, no BG core: nt/vref
final values are seed-charge endpoints, NOT BG regulation.
"""
import pathlib, re, subprocess, sys
M = pathlib.Path(__file__).parent
aug = (M / 'bg119_aux_augmented.spice').read_text().splitlines()
dev = []
for line in aug:
    m = re.match(r'M(\S+) (\S+) (\S+) (\S+) (\S+) (\S+) w=([\d.]+)u l=([\d.]+)u', line)
    if m:
        n, d, g, s, b, typ, w, l = m.groups()
        dev.append(f'X{n} {d} {g} {s} {b} {typ} w={w}u l={l}u m=1 par=1')
        continue
    m = re.match(r'R(\S+) (\S+) (\S+) (\S+) (\d+) ppolyf_u_3k', line)
    if m:
        n, a, b, bulk, ohms = m.groups()
        dev.append(f'R{n} {a} {b} {ohms}')
        continue
    m = re.match(r'C(\S+) (\S+) (\S+) cap_mim_2f0fF W=([\d.]+)u L=([\d.]+)u', line)
    if m:
        n, bot, top, w, l = m.groups()
        dev.append(f'C{n} {top} {bot} {2e-15 * float(w) * float(l):.4g}')
        continue
assert len(dev) == 61, len(dev)
pex = (M / 'pex_caps.spice').read_text()
for tag, extra in [('schematic', ''), ('pex', pex)]:
    deck = f"""Mission119 AUX {tag}
.include /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice
.lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice typical
.options temp=27
Vdd vdd 0 PWL(0 0 10u 3.3 200u 3.3)
Vss vss 0 0
Vch ch 0 PULSE(0 3.3 20u 0.1u 0.1u 4.9u 10u)
Vchb chb 0 PULSE(3.3 0 20u 0.1u 0.1u 4.9u 10u)
Vg1 gsin1x 0 0.65
Rg1 gsin1x gsin1 10k
Vg2 gsin2x 0 0.75
Rg2 gsin2x gsin2 10k
Vsnd sndx 0 1.65
Rsnd1 sndx snd1 10k
Rsnd2 sndx snd2 10k
Cssc1 ssc1 vss 1p
Cssc2 ssc2 vss 1p
Rpg pg vss 100k
Ivbc vdd vbc 1u
Cnbload nb vss 1p
{chr(10).join(dev)}
{extra}
.tran 0.05u 200u
.control
run
meas tran st_15u find v(st) at=15u
meas tran stb_15u find v(stb) at=15u
meas tran vref_max max v(vref)
meas tran nt1_max max v(nt1)
meas tran nt2_max max v(nt2)
meas tran st_final find v(st) at=199u
meas tran stb_final find v(stb) at=199u
meas tran vref_final find v(vref) at=199u
meas tran nt1_final find v(nt1) at=199u
meas tran pg_final find v(pg) at=199u
meas tran vbc_final find v(vbc) at=199u
meas tran idd_final find i(Vdd) at=199u
meas tran ssc1_pp pp v(ssc1) from=150u to=200u
.endc
.end
"""
    (M / f'sim119_{tag}.spice').write_text(deck)
    r = subprocess.run(['ngspice', '-b', f'sim119_{tag}.spice'],
                       cwd=M, capture_output=True, text=True, timeout=600)
    (M / f'sim119_{tag}.log').write_text(r.stdout + r.stderr)
    print(f'== {tag} exit {r.returncode}')
    for line in (r.stdout + r.stderr).splitlines():
        if re.match(r'\s*(st_|stb_|vref_|nt1_|nt2_|pg_|vbc_|idd_|ssc1_)', line):
            print(' ', line.strip())
