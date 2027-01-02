// tb_chip_top_iface.v -- Mission174 integration TB (candidate).
// NOT RUN in Mission174: no iverilog/verilator/yosys in this VM
// session (checked PATH + apt). Run when tools return:
//   iverilog -g2012 -o tb_iface.vvp rtl/*.v -s tb_chip_top_iface
//   vvp tb_iface.vvp        (expect "TB_IFACE PASS")
// Note: rtl/soc_mem.v must elaborate WITHOUT GF180_SRAM_MACRO
// (behavioural SRAM) for this TB; BOOT_ENABLE=1 holds CPU in
// reset, so the TB forces the CPU bus inside u_soc to exercise
// the 0x4000_0080 analog cfg decode + analog_if + CIC enable
// path. This tests decode/integration glue only, not firmware.
`timescale 1ns/1ps
`default_nettype none
module tb_chip_top_iface;
    reg clk=0, mclk=0, rtc_clk=0, rst_n=0;
    reg por_out=0, bo_valid=0;
    reg cvp=1,cvb=0,cip=0,cib=1,cnp=1,cnb=0;
    wire clk_en, clk_m;
    wire [7:0] s_a,sb_a,s_b,sb_b; wire [5:0] t_a,tb_a,t_b,tb_b;
    wire bch,bchb,sch,schb,st_a,stb_a,st_b,stb_b,ph1,ph2,ph3;
    wire ckq1,ckq2,ckqb1,ckqb2,ckqh,ckqhb,cks1,cks2,cks3;
    wire cksb1,cksb2,cksb3,cksh,ckshb;
    wire phi1,phi2,comp_clk1n,comp_clk2,latch_en;
    wire dit_v,ditb_v,dit_i,ditb_i,dit_n,ditb_n;
    wire uart_txd, spi_sck, spi_mosi, cpu_fault, lcd_pol;
    wire [3:0] spi_cs_n, lcd_com; wire [31:0] lcd_seg;
    wire relay_coil_set, relay_coil_reset;
    integer errors=0, cic_pulses=0;

    chip_top_iface dut (
        .clk(clk), .mclk(mclk), .rtc_clk(rtc_clk), .rst_n(rst_n),
        .por_out(por_out), .bo_valid(bo_valid),
        .comp_v_outp(cvp), .comp_v_outb(cvb),
        .comp_i_outp(cip), .comp_i_outb(cib),
        .comp_n_outp(cnp), .comp_n_outb(cnb),
        .clk_en(clk_en), .clk_m(clk_m),
        .bg_s_a(s_a), .bg_sb_a(sb_a), .bg_s_b(s_b), .bg_sb_b(sb_b),
        .bg_t_a(t_a), .bg_tb_a(tb_a), .bg_t_b(t_b), .bg_tb_b(tb_b),
        .bg_bch(bch), .bg_bchb(bchb), .bg_sch(sch), .bg_schb(schb),
        .bg_st_a(st_a), .bg_stb_a(stb_a),
        .bg_st_b(st_b), .bg_stb_b(stb_b),
        .bg_ph1(ph1), .bg_ph2(ph2), .bg_ph3(ph3),
        .bg_ckq1(ckq1), .bg_ckq2(ckq2),
        .bg_ckqb1(ckqb1), .bg_ckqb2(ckqb2),
        .bg_ckqh(ckqh), .bg_ckqhb(ckqhb),
        .bg_cks1(cks1), .bg_cks2(cks2), .bg_cks3(cks3),
        .bg_cksb1(cksb1), .bg_cksb2(cksb2), .bg_cksb3(cksb3),
        .bg_cksh(cksh), .bg_ckshb(ckshb),
        .adc_phi1(phi1), .adc_phi2(phi2),
        .adc_comp_clk1n(comp_clk1n), .adc_comp_clk2(comp_clk2),
        .adc_latch_en(latch_en),
        .adc_dit_v(dit_v), .adc_ditb_v(ditb_v),
        .adc_dit_i(dit_i), .adc_ditb_i(ditb_i),
        .adc_dit_n(dit_n), .adc_ditb_n(ditb_n),
        .uart_rxd(1'b1), .uart_txd(uart_txd),
        .spi_sck(spi_sck), .spi_mosi(spi_mosi), .spi_miso(1'b1),
        .spi_cs_n(spi_cs_n), .lcd_com(lcd_com), .lcd_seg(lcd_seg),
        .lcd_pol(lcd_pol), .relay_zc(1'b0), .relay_fb(1'b1),
        .relay_coil_set(relay_coil_set),
        .relay_coil_reset(relay_coil_reset),
        .cpu_fault(cpu_fault));

    always #50 clk = ~clk;          // 10 MHz
    always #38 mclk = ~mclk;        // ~13.16 MHz (ratio only)
    always @(posedge mclk)
        if (dut.bit_valid_out) cic_pulses = cic_pulses + 1;

    task check(input cond, input [255:0] name);
        begin if (!cond) begin errors=errors+1;
            $display("FAIL: %0s (t=%0t)", name, $time); end
        else $display("ok: %0s", name); end
    endtask

    // Force one CPU MMIO write through soc_full_iface decode.
    task mmio_wr(input [31:0] addr, input [31:0] data);
        begin
            @(negedge clk);
            force dut.u_soc.bus_addr  = addr;
            force dut.u_soc.bus_wdata = data;
            force dut.u_soc.bus_we    = 1'b1;
            force dut.u_soc.bus_req   = 1'b1;
            @(negedge clk);
            force dut.u_soc.bus_req   = 1'b0;
            force dut.u_soc.bus_we    = 1'b0;
            release dut.u_soc.bus_addr;
            release dut.u_soc.bus_wdata;
            release dut.u_soc.bus_we;
            release dut.u_soc.bus_req;
        end
    endtask

    initial begin
        #500 rst_n = 1; #500;
        check(clk_en===0 && clk_m===0, "reset CLK_EN/M=0");
        check(s_a===0 && sb_a===8'hFF, "reset trim default");
        check(phi1===0 && phi2===0, "adc_timing parked, CLK_EN=0");
        // trim shadow 0x4000_0084, commit via CTRL 0x4000_0080
        mmio_wr(32'h4000_0084, 32'h0ABC_1234);
        mmio_wr(32'h4000_0080, 32'h0000_0100); // trim commit
        #200;
        check(s_a===8'h34 && sb_a===8'hCB, "MMIO trim commit sA/sbA");
        check(clk_en===0, "CLK_EN held: POR/BO not yet good");
        por_out = 1; bo_valid = 1;
        mmio_wr(32'h4000_0080, 32'h0000_0005); // bg_ctrl_en+clk_en_req
        #3000;
        check(clk_en===1, "CLK_EN asserts after POR/BO+trim+req");
        cic_pulses = 0; #20000;
        check(cic_pulses > 5, "bit_valid_out pulses reach CICs");
        check(dut.v_bit===1 && dut.i_bit===0 && dut.in_bit===1,
              "COMP bits captured to CIC inputs");
        bo_valid = 0; #200;
        check(clk_en===0, "async BO loss kills CLK_EN");
        if (errors==0) $display("TB_IFACE PASS");
        else $display("TB_IFACE FAIL errors=%0d", errors);
        $finish;
    end
endmodule
`default_nettype wire
