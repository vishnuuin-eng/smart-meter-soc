`timescale 1ns/1ps
module tb_exec_window_guard;
  reg [31:0] addr; reg boot_done, ovl_valid, busy;
  reg [12:0] rlen, olen; wire ok;
  integer pass=0, fail=0;
  exec_window_guard dut(.fetch_addr(addr),.boot_done(boot_done),
    .resident_len(rlen),.overlay_valid(ovl_valid),
    .overlay_len(olen),.load_busy(busy),.fetch_ok(ok));
  task check; input [31:0] a; input exp; input [255:0] name;
    begin addr=a; #1;
      if (ok===exp) begin pass=pass+1; $display("PASS %0s addr=%h ok=%b",name,a,ok); end
      else begin fail=fail+1; $display("FAIL %0s addr=%h ok=%b exp=%b",name,a,ok,exp); end
    end endtask
  initial begin
    boot_done=0; ovl_valid=0; busy=0; rlen=13'h1200; olen=13'h0800;
    check(32'h0000,0,"no boot no exec");
    boot_done=1;
    check(32'h0000,1,"resident start");
    check(32'h11fc,1,"resident last word");
    check(32'h1200,0,"resident stale tail");
    check(32'h13fc,0,"resident window stale tail");
    check(32'h1400,0,"overlay not valid");
    ovl_valid=1;
    check(32'h1400,1,"overlay start");
    check(32'h1bfc,1,"overlay last word");
    check(32'h1c00,0,"overlay stale tail prev longer image");
    check(32'h1ffc,0,"overlay window end stale");
    check(32'h2000,0,"above imem");
    check(32'h40001400,0,"alias rejected");
    // Reload: valid must drop / busy closes bank1 + cold resident,
    // hot bank0 ISR/poll keeps running.
    busy=1; ovl_valid=0;
    check(32'h0800,1,"hot bank0 during load");
    check(32'h1000,0,"cold resident during load");
    check(32'h1400,0,"overlay during reload TOCTOU");
    // Even if a bug left overlay_valid set, busy closes it.
    ovl_valid=1;
    check(32'h1400,0,"busy overrides stale valid");
    busy=0;
    // Shorter replacement overlay: old tail no longer executable.
    olen=13'h0400;
    check(32'h17fc,1,"short overlay last");
    check(32'h1800,0,"short overlay old tail");
    // Corrupt lengths fail closed.
    rlen=13'h1800; check(32'h0800,0,"resident_len over base corrupt");
    rlen=13'h1200; olen=13'h0e00; check(32'h1400,0,"overlay_len over imem corrupt");
    $display("RESULT pass=%0d fail=%0d",pass,fail);
    if (fail) $fatal(1,"guard failures");
    $finish;
  end
endmodule
