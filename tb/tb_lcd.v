`timescale 1ns/1ps
// Unit test for rtl/lcd.v (milestone 5t): 4 COM x 32 SEG scan engine.
// DIV=3 -> 4 clk/phase, 32 clk/full AC frame. Checks: disabled blank,
// COM one-hot sequence 0,1,2,3,0.. with polarity flipping each half
// frame, seg_out == fb[com] XOR pol every phase (=> zero net DC per
// segment over a frame), frame_pend + irq at frame end, W1C clear,
// all-on override, blink blanking alternate frames (shift=0), FB
// readback, STATUS frame counter.
// Build+run from project/meter/:
//   iverilog -o tb/sim_lcd tb/tb_lcd.v rtl/lcd.v && vvp tb/sim_lcd
module tb;
  reg clk = 0, rst_n = 0;
  wire [3:0] com_out;
  wire [31:0] seg_out;
  wire pol_out, irq;
  reg bus_req = 0, bus_we = 0;
  reg [5:2] bus_addr = 0;
  reg [31:0] bus_wdata = 0;
  wire [31:0] bus_rdata;

  lcd dut (.clk(clk), .rst_n(rst_n), .com_out(com_out),
           .seg_out(seg_out), .pol_out(pol_out),
           .bus_req(bus_req), .bus_we(bus_we), .bus_addr(bus_addr),
           .bus_wdata(bus_wdata), .bus_rdata(bus_rdata), .irq(irq));
  always #5 clk = ~clk;

  integer errors = 0;
  task check(input cond, input [1023:0] msg);
    begin
      if (!cond) begin errors = errors + 1; $display("FAIL: %0s", msg); end
      else $display("ok: %0s", msg);
    end
  endtask

  task wr(input [3:0] a, input [31:0] d);
    begin
      @(negedge clk); bus_req = 1; bus_we = 1; bus_addr = a; bus_wdata = d;
      @(negedge clk); bus_req = 0; bus_we = 0;
    end
  endtask
  task rd(input [3:0] a, output [31:0] d);
    begin
      @(negedge clk); bus_req = 1; bus_we = 0; bus_addr = a;
      #1 d = bus_rdata;
      @(negedge clk); bus_req = 0;
    end
  endtask

  reg [31:0] fb [0:3];
  reg [31:0] r;
  integer i, ph, bad, frames0;
  reg [2:0] seen_phase;
  reg [31:0] cap_seg [0:7];
  reg [3:0]  cap_com [0:7];
  reg        cap_pol [0:7];

  // capture one sample per phase: wait for phase change, sample mid-phase
  task capture_frame;
    begin
      // sync to start of phase 0 (com0, pol0) following a frame boundary:
      // wait until phase==7 then phase==0 via STATUS is racy; instead
      // watch com/pol directly for the pol 1->0, com3->com0 transition
      wait (pol_out === 1'b1 && com_out === 4'b1000);
      wait (pol_out === 1'b0 && com_out === 4'b0001);
      for (ph = 0; ph < 8; ph = ph + 1) begin
        repeat (2) @(posedge clk); #1;   // mid-phase (phase = 4 clk)
        cap_com[ph] = com_out; cap_seg[ph] = seg_out; cap_pol[ph] = pol_out;
        if (ph != 7) begin
          // advance to next phase
          seen_phase = {pol_out, (com_out==4'b1000)?2'd3:(com_out==4'b0100)?2'd2:
                        (com_out==4'b0010)?2'd1:2'd0};
          wait ({pol_out, (com_out==4'b1000)?2'd3:(com_out==4'b0100)?2'd2:
                 (com_out==4'b0010)?2'd1:2'd0} !== seen_phase);
        end
      end
    end
  endtask

  initial begin
    fb[0] = 32'h0000_00FF; fb[1] = 32'h0F0F_0F0F;
    fb[2] = 32'hAAAA_5555; fb[3] = 32'h8000_0001;
    repeat (4) @(posedge clk); rst_n = 1;
    repeat (2) @(posedge clk);
    check(com_out === 4'd0 && seg_out === 32'd0, "disabled: com/seg blank");

    wr(4'd1, 32'd3);                       // DIV=3
    for (i = 0; i < 4; i = i + 1) wr(4'd4 + i[3:0], fb[i]);
    rd(4'd6, r);
    check(r === fb[2], "FB2 readback");
    rd(4'd1, r);
    check(r === 32'd3, "DIV readback");
    wr(4'd0, 32'h2 | 32'h1);               // en + irq_en

    capture_frame;
    bad = 0;
    for (ph = 0; ph < 8; ph = ph + 1) begin
      if (cap_com[ph] !== (4'b0001 << (ph % 4))) bad = bad + 1;
      if (cap_pol[ph] !== (ph >= 4)) bad = bad + 1;
      if (cap_seg[ph] !== (fb[ph % 4] ^ {32{(ph >= 4)}})) bad = bad + 1;
    end
    check(bad == 0, "8 phases: com one-hot seq, pol flip, seg=fb^pol (zero DC)");

    // frame_pend + irq set at frame end; W1C clears
    wait (irq === 1'b1);
    rd(4'd2, r);
    check(r[0] === 1'b1, "STATUS frame_pend set");
    frames0 = (r >> 8) & 32'hFFFF;
    check(frames0 >= 1, "STATUS frame_count advancing");
    wr(4'd2, 32'd1);
    // irq may re-assert at next frame end 32 clk later; check promptly
    #1 check(irq === 1'b0, "W1C clears frame_pend/irq");

    // all-on override
    wr(4'd0, 32'h1 | 32'h8);               // en + all_on, irq off
    capture_frame;
    bad = 0;
    for (ph = 0; ph < 8; ph = ph + 1)
      if (cap_seg[ph] !== {32{(ph < 4)}}) bad = bad + 1;
    check(bad == 0, "all_on: every segment on both polarities");
    wr(4'd0, 32'h1);                       // en only

    // blink shift=0: blank on alternate frames (frame_cnt[0]=1)
    wr(4'd0, 32'h1 | 32'h4 | (32'd0 << 4)); // en + blink, shift 0
    begin : blink_check
      integer f, blank_frames, lit_frames;
      blank_frames = 0; lit_frames = 0;
      for (f = 0; f < 4; f = f + 1) begin
        capture_frame;
        // phase0 seg: fb0 if lit, 0 if blink-blanked
        if (cap_seg[0] === 32'd0) blank_frames = blank_frames + 1;
        else if (cap_seg[0] === fb[0]) lit_frames = lit_frames + 1;
      end
      $display("  blink: lit=%0d blank=%0d of 4 frames", lit_frames, blank_frames);
      check(lit_frames == 2 && blank_frames == 2,
            "blink shift0: alternate lit/blank frames");
    end

    // disable blanks immediately and stops frame counting
    wr(4'd0, 32'd0);
    repeat (4) @(posedge clk);
    check(com_out === 4'd0 && seg_out === 32'd0 && pol_out === 1'b0,
          "disable: outputs blank");
    rd(4'd2, r); frames0 = (r >> 8) & 32'hFFFF;
    repeat (100) @(posedge clk);
    rd(4'd2, r);
    check(((r >> 8) & 32'hFFFF) == frames0, "disabled: frame_count frozen");

    if (errors == 0) $display("tb_lcd PASS");
    else $display("tb_lcd FAIL (%0d errors)", errors);
    $finish;
  end

  initial begin
    #200000; $display("tb_lcd TIMEOUT"); $finish;
  end
endmodule
