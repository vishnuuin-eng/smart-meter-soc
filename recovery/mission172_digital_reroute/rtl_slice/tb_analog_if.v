// tb_analog_if.v -- self-checking TB for analog_if (Mission172A).
`timescale 1ns/1ps
`default_nettype none
module tb_analog_if;
    reg clk=0, mclk=0, rst_n=0;
    reg cfg_req=0, cfg_we=0; reg [3:0] cfg_addr=0; reg [31:0] cfg_wdata=0;
    wire [31:0] cfg_rdata;
    reg por_out=0, bo_valid=0;
    reg cvp=1,cvb=0,cip=0,cib=1,cnp=1,cnb=0, bit_valid_in=0;
    wire clk_en, clk_m, bias_valid, por_ok, trim_loaded, adc_timing_en;
    wire [7:0] s_a,sb_a,s_b,sb_b; wire [5:0] t_a,tb_a,t_b,tb_b;
    wire bch,bchb,sch,schb,st_a,stb_a,st_b,stb_b,ph1,ph2,ph3;
    wire ckq1,ckq2,ckqb1,ckqb2,ckqh,ckqhb,cks1,cks2,cks3;
    wire cksb1,cksb2,cksb3,cksh,ckshb;
    wire v_bit,i_bit,in_bit,bit_valid_out;
    integer errors=0;

    analog_if dut(.clk(clk),.mclk(mclk),.rst_n(rst_n),
        .cfg_req(cfg_req),.cfg_we(cfg_we),.cfg_addr(cfg_addr),
        .cfg_wdata(cfg_wdata),.cfg_rdata(cfg_rdata),
        .por_out(por_out),.bo_valid(bo_valid),
        .comp_v_outp(cvp),.comp_v_outb(cvb),
        .comp_i_outp(cip),.comp_i_outb(cib),
        .comp_n_outp(cnp),.comp_n_outb(cnb),
        .bit_valid_in(bit_valid_in),.clk_en(clk_en),.clk_m(clk_m),
        .bg_s_a(s_a),.bg_sb_a(sb_a),.bg_s_b(s_b),.bg_sb_b(sb_b),
        .bg_t_a(t_a),.bg_tb_a(tb_a),.bg_t_b(t_b),.bg_tb_b(tb_b),
        .bg_bch(bch),.bg_bchb(bchb),.bg_sch(sch),.bg_schb(schb),
        .bg_st_a(st_a),.bg_stb_a(stb_a),.bg_st_b(st_b),.bg_stb_b(stb_b),
        .bg_ph1(ph1),.bg_ph2(ph2),.bg_ph3(ph3),
        .bg_ckq1(ckq1),.bg_ckq2(ckq2),.bg_ckqb1(ckqb1),.bg_ckqb2(ckqb2),
        .bg_ckqh(ckqh),.bg_ckqhb(ckqhb),.bg_cks1(cks1),.bg_cks2(cks2),
        .bg_cks3(cks3),.bg_cksb1(cksb1),.bg_cksb2(cksb2),.bg_cksb3(cksb3),
        .bg_cksh(cksh),.bg_ckshb(ckshb),
        .v_bit(v_bit),.i_bit(i_bit),.in_bit(in_bit),
        .bit_valid_out(bit_valid_out),.bias_valid(bias_valid),
        .por_ok(por_ok),.trim_loaded(trim_loaded),
        .adc_timing_en(adc_timing_en));

    always #50 clk = ~clk;          // 10 MHz
    always #38 mclk = ~mclk;        // ~13.16 MHz (ratio only)

    task check(input cond, input [255:0] name);
        begin if (!cond) begin errors=errors+1;
            $display("FAIL: %0s (t=%0t)", name, $time); end
        else $display("ok: %0s", name); end
    endtask
    task cfgwr(input [3:0] a, input [31:0] d);
        begin @(negedge clk); cfg_req=1; cfg_we=1; cfg_addr=a;
              cfg_wdata=d; @(negedge clk); cfg_req=0; cfg_we=0; end
    endtask

    initial begin
        #200 rst_n=1; #300;
        // 1 safe defaults
        check(clk_en===0 && clk_m===0, "reset CLK_EN/M=0");
        check(s_a===0 && sb_a===8'hFF && t_b===0 && tb_b===6'h3F,
              "reset trim default + complements");
        check(bch===0 && bchb===1 && schb===1 && stb_a===1 &&
              ckqb1===1 && cksb3===1 && ckshb===1 && ph1===0,
              "reset BG ctrl safe pattern");
        check(!trim_loaded && !por_ok && !bias_valid, "reset status");
        // 2 shadow write does not disturb active until commit
        cfgwr(4'h1, {4'b0, 6'h2A,6'h15,8'hA5,8'h3C}); // tB tA sB sA
        check(s_a===8'h00, "shadow write: active unchanged");
        cfgwr(4'h0, 32'h100);                        // trim commit
        check(s_a===8'h3C && sb_a===~8'h3C && s_b===8'hA5 &&
              t_a===6'h15 && t_b===6'h2A && tb_a===~6'h15,
              "commit: active trim + complements atomic");
        check(trim_loaded===1, "trim_loaded set");
        // 3 CLK_EN blocked until POR+BO, then asserts
        cfgwr(4'h0, 32'h001);                        // clk_en_req
        #1000; check(clk_en===0, "CLK_EN blocked: no POR/BO");
        por_out=1; #1000;
        check(clk_en===0 && por_ok===1, "CLK_EN blocked: no BO");
        bo_valid=1; #1000;
        check(clk_en===1 && adc_timing_en===1 && bias_valid===1,
              "CLK_EN asserts after POR+BO+trim");
        // 4 commit blocked while running
        cfgwr(4'h1, 32'h0FFFFFFF);
        cfgwr(4'h0, 32'h101);                        // req + commit
        check(s_a===8'h3C, "commit blocked while CLK_EN req");
        cfg_addr=4'h3; #10;
        check(cfg_rdata[7]===1, "commit_blocked sticky in STATUS");
        // 5 bit capture + differential fault
        @(negedge mclk) bit_valid_in=1;
        @(negedge mclk) bit_valid_in=0;
        check(v_bit===1 && i_bit===0 && in_bit===1, "COMP capture P");
        check(bit_valid_out===1, "bit_valid_out strobe");
        cvb=1;                                        // OUTP==OUTB
        @(negedge mclk) bit_valid_in=1;
        @(negedge mclk) bit_valid_in=0; cvb=0;
        cfg_addr=4'h3; #10;
        check(cfg_rdata[6]===1, "comp diff fault sticky");
        cfgwr(4'h0, 32'h401);                         // fault clear+req
        #600; cfg_addr=4'h3; #10;
        check(cfg_rdata[6]===0 && cfg_rdata[7]===0, "faults cleared");
        // 6 async kill on BO loss (no clock edge needed)
        #17 bo_valid=0; #5;
        check(clk_en===0, "async CLK_EN kill on BO loss");
        bo_valid=1; #1000;
        check(clk_en===1, "CLK_EN re-asserts (sync release)");
        // 7 BG ctrl shadow/commit/enable + safe override when disabled
        cfgwr(4'h0, 32'h000);                         // stop clock req
        #500; check(clk_en===0, "CLK_EN off on req clear");
        cfgwr(4'h2, 32'h0000001);                     // bch=1 in shadow
        cfgwr(4'h0, 32'h200);                         // ctrl commit
        check(bch===0 && bchb===1, "ctrl disabled: safe pattern held");
        cfgwr(4'h0, 32'h004);                         // bg_ctrl_en
        check(bch===1 && bchb===0, "ctrl enabled: active pattern out");
        // 8 trim gate: fresh reset, no commit -> CLK_EN blocked,
        //    override releases
        rst_n=0; #200; rst_n=1; por_out=1; bo_valid=1;
        cfgwr(4'h0, 32'h001); #1000;
        check(clk_en===0, "CLK_EN blocked: trim not loaded");
        cfgwr(4'h0, 32'h011); #1000;                  // +override
        check(clk_en===1, "override releases trim gate");
        if (errors==0) $display("TB PASS (all checks)");
        else $display("TB FAIL errors=%0d", errors);
        $finish;
    end
endmodule
`default_nettype wire
