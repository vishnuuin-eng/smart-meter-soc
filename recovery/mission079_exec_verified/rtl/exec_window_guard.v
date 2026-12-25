// Mission079 prototype: executed bytes == verified bytes.
// Fetch is allowed only inside the exact byte ranges whose
// contents were verified after being copied on-chip:
// resident [0,resident_len) and overlay
// [OVERLAY_BASE, OVERLAY_BASE+overlay_len). Stale SRAM bytes
// beyond a shorter verified image (previous overlay/resident
// tail) are NOT executable. Any load in progress, reset, or
// invalid flag closes the corresponding window. This module
// is combinational; integrator registers fetch_bad to match
// synchronous SRAM timing (as soc_full8 already does).
`default_nettype none
module exec_window_guard #(
    parameter [12:0] OVERLAY_BASE = 13'h1400,
    parameter [13:0] IMEM_BYTES   = 14'h2000
) (
    input  wire [31:0] fetch_addr,
    input  wire        boot_done,      // resident verified+copied
    input  wire [12:0] resident_len,   // latched only on success
    input  wire        overlay_valid,  // overlay verified+copied
    input  wire [12:0] overlay_len,    // latched only on success
    input  wire        load_busy,      // any (re)load in progress
    output wire        fetch_ok
);
    wire [12:0] a = fetch_addr[12:0];
    wire addr_in_imem = (fetch_addr[31:13] == 19'd0) &&
                        ({1'b0,a} < IMEM_BYTES);
    wire in_resident = boot_done && !load_busy &&
                       (a < resident_len) &&
                       (resident_len <= OVERLAY_BASE);
    wire [13:0] ovl_end = {1'b0, OVERLAY_BASE} + {1'b0, overlay_len};
    wire in_overlay = overlay_valid && !load_busy &&
                      (a >= OVERLAY_BASE) &&
                      ({1'b0, a} < ovl_end) &&
                      (ovl_end <= IMEM_BYTES);
    // During an overlay load the resident hot set in bank0
    // (<0x1000, linker/call-graph enforced) must keep running;
    // boot_done resident window above OVERLAY_BASE is cold code
    // and is closed by load_busy via in_resident=0, so allow
    // bank0 explicitly while loading. Bank1 is never allowed
    // while load_busy.
    wire in_hot_bank0 = boot_done && load_busy && (a < 13'h1000) &&
                        (a < resident_len);
    assign fetch_ok = addr_in_imem &&
                      (in_resident || in_overlay || in_hot_bank0);
endmodule
`default_nettype wire
