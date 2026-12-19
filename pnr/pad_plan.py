#!/usr/bin/env python3
"""Milestone 5ag: pad-ring plan + chip_pads.v wrapper generator.

Pad library: gf180mcu_ocd_io (same family as the OCD SRAM macros;
only ocd_io has analog vdd/vss pads and asig_3p3 -- fd_io has
neither). Every pad cell is 75 x 350 um, corner 355 x 355 um
(LEF-measured), so the ring is 350 um deep on every side: the ring,
not the core, now sets the die size. Cell control semantics were
measured by transistor sim (pnr/run_pad_sims.py, PAD_RESULTS.md):
CS=1 Schmitt (425 mV hyst) / CS=0 CMOS (Vth ~1.09 V), PDRV
00/01/10/11 = 1x/2x/3x/4x drive (3.2/6.4/9.6/12.9 mA source @2.9 V),
PU/PD ~12.5 uA, SL no measurable effect at 1x into 10 pF.

Rev A keeps the 8 ADC-digital pins as test pads (bitstreams in,
phi/clk/en out) so the modulator can be probed before the analog
block is laid out; the product depopulates them (79 -> 71 pads).
Analog sense pads (3 differential pairs) + AVDD/AVSS are in the
ring now; their core-side nets wait for the AFE layout.
"""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
RTL = os.path.join(HERE, "..", "rtl", "chip_pads.v")
JSON_OUT = os.path.join(HERE, "pad_plan.json")

# (pad_name, side, kind, core_signal_or_None, config)
# kind: in_c in_s out asig dvdd dvss avdd avss vdd vss brk5
# 5az: dvdd/dvss = IO supply only (VDD pin noconn in dvdd cell);
# core VDD/VSS exits __vdd/__vss pads on Metal2 inner-edge fingers.
# Added one core vdd/vss pair per side + brk_s0 so the south analog
# VDD segment (avdd) is isolated at both ends (brk5 passes VSS).
# config for out: PDRV value; for in: 'PU'/'PD'/'' pull
PADS = [
    # South: analog sense + clocks/reset (quiet side, away from LCD/SPI)
    ("brk_s0",      "S", "brk5", None, ""),   # analog segment west break (5az)
    ("avss",        "S", "avss", None, ""),
    ("v_sense_p",   "S", "asig", "av_v_sense_p", ""),
    ("v_sense_n",   "S", "asig", "av_v_sense_n", ""),
    ("avdd",        "S", "avdd", None, ""),
    ("i_sense_p",   "S", "asig", "av_i_sense_p", ""),
    ("i_sense_n",   "S", "asig", "av_i_sense_n", ""),
    ("in_sense_p",  "S", "asig", "av_in_sense_p", ""),
    ("in_sense_n",  "S", "asig", "av_in_sense_n", ""),
    ("brk_s1",      "S", "brk5", None, ""),   # analog/digital rail break
    ("dvss_s",      "S", "dvss", None, ""),
    ("rtc_clk",     "S", "in_s", "rtc_clk", ""),
    ("clk",         "S", "in_c", "clk", ""),
    ("mclk",        "S", "in_c", "mclk", ""),
    ("rst_n",       "S", "in_s", "rst_n", "PU"),
    ("dvdd_s",      "S", "dvdd", None, ""),
    ("vdd_s",       "S", "vdd", None, ""),   # core supply (5az)
    ("vss_s",       "S", "vss", None, ""),
    # West: comms + relay
    ("dvdd_w",      "W", "dvdd", None, ""),
    ("uart_rxd",    "W", "in_s", "uart_rxd", "PU"),
    ("uart_txd",    "W", "out",  "uart_txd", 1),
    ("spi_sck",     "W", "out",  "spi_sck", 1),
    ("spi_mosi",    "W", "out",  "spi_mosi", 1),
    ("spi_miso",    "W", "in_c", "spi_miso", "PU"),
    ("spi_cs_n0",   "W", "out",  "spi_cs_n[0]", 1),
    ("spi_cs_n1",   "W", "out",  "spi_cs_n[1]", 1),
    ("spi_cs_n2",   "W", "out",  "spi_cs_n[2]", 1),
    ("spi_cs_n3",   "W", "out",  "spi_cs_n[3]", 1),
    ("dvss_w",      "W", "dvss", None, ""),
    ("vdd_w",       "W", "vdd", None, ""),
    ("vss_w",       "W", "vss", None, ""),
    ("relay_zc",    "W", "in_s", "relay_zc", ""),
    ("relay_fb",    "W", "in_s", "relay_fb", "PU"),
    ("relay_coil_set",   "W", "out", "relay_coil_set", 3),
    ("relay_coil_reset", "W", "out", "relay_coil_reset", 3),
    ("cpu_fault",   "W", "out",  "cpu_fault", 0),
    # North: LCD seg[0..15] + com/pol
    ("dvdd_n",      "N", "dvdd", None, ""),
] + [(f"lcd_seg{i}", "N", "out", f"lcd_seg[{i}]", 0) for i in range(16)] + [
    ("lcd_com0",    "N", "out",  "lcd_com[0]", 0),
    ("lcd_com1",    "N", "out",  "lcd_com[1]", 0),
    ("lcd_com2",    "N", "out",  "lcd_com[2]", 0),
    ("lcd_com3",    "N", "out",  "lcd_com[3]", 0),
    ("lcd_pol",     "N", "out",  "lcd_pol", 0),
    ("dvss_n",      "N", "dvss", None, ""),
    ("vdd_n",       "N", "vdd", None, ""),
    ("vss_n",       "N", "vss", None, ""),
    # East: LCD seg[16..31] + ADC test pads (rev A only)
    ("dvdd_e",      "E", "dvdd", None, ""),
] + [(f"lcd_seg{i}", "E", "out", f"lcd_seg[{i}]", 0) for i in range(16, 32)] + [
    ("adc_phi1",    "E", "out",  "adc_phi1", 0),
    ("adc_phi2",    "E", "out",  "adc_phi2", 0),
    ("adc_comp_clk1n", "E", "out", "adc_comp_clk1n", 0),
    ("adc_comp_clk2",  "E", "out", "adc_comp_clk2", 0),
    ("adc_latch_en",   "E", "out", "adc_latch_en", 0),
    ("v_bit",       "E", "in_c", "v_bit", ""),
    ("i_bit",       "E", "in_c", "i_bit", ""),
    ("in_bit",      "E", "in_c", "in_bit", ""),
    ("dvss_e",      "E", "dvss", None, ""),
    ("vdd_e",       "E", "vdd", None, ""),
    ("vss_e",       "E", "vss", None, ""),
]

PAD_W, PAD_H, CORNER = 75.0, 350.0, 355.0  # um, LEF
LOGIC_MM2 = 0.966          # 5al logic incl AES+TRNG
SRAM_MM2 = 1.865           # 12x OCD macros (8 KB imem + 4 KB dmem)
SRAM16_MM2 = SRAM_MM2 + 1.243   # +8 macros for 16 KB imem (5af option 1)
AFE_MM2 = 0.33             # est: 3 modulator channels + shared bandgap


def side_capacity(die_um):
    return int((die_um - 2 * CORNER) // PAD_W)


def gen_verilog():
    sig_pads = [p for p in PADS if p[2] in ("in_c", "in_s", "out", "asig")]
    lines = [
        "// chip_pads.v -- pad-ring wrapper (milestone 5ag, GENERATED by",
        "// pnr/pad_plan.py; edit the plan, not this file).",
        "// gf180mcu_ocd_io pads around chip_top. Control semantics measured",
        "// by transistor sim (pnr/run_pad_sims.py): CS=1 Schmitt, PDRV",
        "// 00/01/10/11 = 1x/2x/3x/4x, PU/PD ~12.5 uA. Outputs: OE=1, IE=0,",
        "// CS=0, SL=1 (slow edge, EMI). Analog sense nets (av_*) wait for",
        "// the AFE layout; ADC-digital pads are rev-A test pads.",
        "`default_nettype none",
        "module chip_pads (",
    ]
    ports = [f"    inout wire pad_{p[0]}" for p in sig_pads]
    lines.append(",\n".join(ports))
    lines.append(");")
    lines.append("    wire [3:0] spi_cs_n;")
    lines.append("    wire [3:0] lcd_com;")
    lines.append("    wire [31:0] lcd_seg;")
    core = {}
    for name, side, kind, sig, cfg in PADS:
        if sig and kind in ("in_c", "in_s", "out"):
            base = sig.split("[")[0]
            if base not in ("spi_cs_n", "lcd_com", "lcd_seg"):
                core[base] = kind
    for base, kind in sorted(core.items()):
        lines.append(f"    wire {base};")
    for name, side, kind, sig, cfg in PADS:
        if kind == "asig":
            lines.append(f"    wire {sig};  // to AFE (not yet laid out)")
    lines.append("")
    lines.append("    chip_top u_core (")
    conns = []
    for base in ["clk", "mclk", "rtc_clk", "rst_n", "v_bit", "i_bit",
                 "in_bit", "adc_phi1", "adc_phi2", "adc_comp_clk1n",
                 "adc_comp_clk2", "adc_latch_en", "uart_rxd", "uart_txd",
                 "spi_sck", "spi_mosi", "spi_miso", "spi_cs_n", "lcd_com",
                 "lcd_seg", "lcd_pol", "relay_zc", "relay_fb",
                 "relay_coil_set", "relay_coil_reset", "cpu_fault"]:
        conns.append(f"        .{base}({base})")
    lines.append(",\n".join(conns))
    lines.append("    );")
    lines.append("")
    for name, side, kind, sig, cfg in PADS:
        inst = f"u_pad_{name}"
        if kind in ("in_c", "in_s"):
            pu = "1'b1" if cfg == "PU" else "1'b0"
            pd = "1'b1" if cfg == "PD" else "1'b0"
            lines.append(
                f"    gf180mcu_ocd_io__{kind} {inst} (.PU({pu}), .PD({pd}), "
                f".PAD(pad_{name}), .Y({sig}));  // {side}")
        elif kind == "out":
            lines.append(
                f"    gf180mcu_ocd_io__bi_t {inst} (.CS(1'b0), .SL(1'b1), "
                f".IE(1'b0), .OE(1'b1), .PU(1'b0), .PD(1'b0), .A({sig}), "
                f".PDRV0(1'b{cfg & 1}), .PDRV1(1'b{(cfg >> 1) & 1}), "
                f".PAD(pad_{name}), .Y());  // {side} PDRV={cfg}")
        elif kind == "asig":
            lines.append(
                f"    gf180mcu_ocd_io__asig_3p3 {inst} "
                f"(.ASIG3V3(pad_{name}));  // {side}, core net {sig}")
        elif kind in ("dvdd", "dvss", "brk5"):
            # keep: no signal ports -> synthesis deletes them
            # otherwise (measured 5an: PadRing "No instance
            # u_pad_avss"); power connection is via PDN/global nets.
            lines.append(f'    (* keep = "true" *) gf180mcu_ocd_io__{kind} {inst} ();  // {side}')
        elif kind in ("avdd", "vdd"):
            lines.append(f'    (* keep = "true" *) gf180mcu_ocd_io__vdd {inst} ();  // {side}')
        elif kind in ("avss", "vss"):
            lines.append(f'    (* keep = "true" *) gf180mcu_ocd_io__vss {inst} ();  // {side}')
    # Corners NOT in RTL (5an): LibreLane Chip flow pad placer
    # (place_corners PAD_CORNER) inserts them; RTL copies would be
    # unplaced duplicates.
    lines.append("endmodule")
    lines.append("`default_nettype wire")
    return "\n".join(lines) + "\n"


def main():
    counts = {}
    for _, side, *_ in PADS:
        counts[side] = counts.get(side, 0) + 1
    total = len(PADS)
    print(f"pads total {total} (incl. 1 brk5; corners inserted by pad placer); "
          f"per side {counts}")
    for die in (2600, 2900, 3100, 3300):
        cap = side_capacity(die)
        core = die - 2 * PAD_H
        core_mm2 = (core / 1000) ** 2
        occ = (LOGIC_MM2 + SRAM_MM2) / core_mm2
        occ_afe = (LOGIC_MM2 + SRAM_MM2 + AFE_MM2) / core_mm2
        occ16 = (LOGIC_MM2 + SRAM16_MM2 + AFE_MM2) / core_mm2
        fit = all(v <= cap for v in counts.values())
        print(f"die {die/1000:.1f}x{die/1000:.1f} mm ({(die/1000)**2:.2f} mm2): "
              f"side cap {cap} pads fit={fit}, core {core/1000:.1f} mm "
              f"({core_mm2:.2f} mm2), occupancy logic+SRAM {occ:.0%}, "
              f"+AFE {occ_afe:.0%}, +AFE+16KB-imem {occ16:.0%}")
    open(RTL, "w").write(gen_verilog())
    json.dump([{"name": n, "side": s, "kind": k, "signal": sig,
                "config": cfg} for n, s, k, sig, cfg in PADS],
              open(JSON_OUT, "w"), indent=1)
    print(f"wrote {RTL} and {JSON_OUT}")


if __name__ == "__main__":
    main()
