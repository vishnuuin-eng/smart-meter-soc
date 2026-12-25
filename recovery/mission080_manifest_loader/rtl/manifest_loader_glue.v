// Mission081 candidate -- UNFROZEN, production HOLD.
// Canonical wiring between boot_verify (REQUIRE_MANIFEST=1)
// and manifest_gate. Exists because the obvious wiring is
// wrong (owner integration probe, Mission080 review):
//
//   manifest_load_ok   = ld_valid && ld_ok    // WRONG
//   manifest_load_fail = ld_valid && !ld_ok   // WRONG
//
// ld_valid/ld_ok are levels holding the PREVIOUS load's
// verdict until the gate samples load_check_req (ld_start)
// and clears them. boot_verify enters S_WAIT_MANIFEST on
// the same edge it pulses load_check_req, so it samples
// manifest_load_* one cycle BEFORE that clear and accepts
// the stale verdict: after one good load an old overlay
// (valid interim MAC, same slot/length/entry, rejected by
// the gate hash) still raised overlay_valid; symmetrically
// a previous failure could reject the next good load.
//
// Correct wiring uses the gate's ld_done pulse, which
// fires exactly once per check with ld_ok already updated:
//
//   manifest_load_ok   = ld_done && ld_ok
//   manifest_load_fail = ld_done && !ld_ok
//
// ld_mac_ok is tied 1 here because boot_verify only pulses
// load_check_req after its interim-MAC tag matched; the
// gate still requires hash AND mac, so the MAC remains
// necessary, never sufficient. rb_base is the SRAM copy
// base: resident at 0, overlay at OVERLAY_BASE (must match
// boot_verify's OVERLAY_BASE parameter).
//
// NOT yet instantiated in soc_full8: REQUIRE_MANIFEST
// stays 0 there until manifest fetch from flash + SRAM
// readback port arbitration are wired (owner: do not
// enable yet). This module + tb_loader_gate.v prove the
// handshake standalone.
`default_nettype none
module manifest_loader_glue #(
    parameter [12:0] OVERLAY_BASE = 13'h1400
) (
    // from boot_verify
    input  wire        load_check_req,
    input  wire        load_kind,       // 0 resident 1 overlay
    input  wire [7:0]  load_slot,
    input  wire [12:0] load_len,
    input  wire [12:0] load_entry_off,
    // to manifest_gate per-load check
    output wire        ld_start,
    output wire        ld_kind,
    output wire [7:0]  ld_slot,
    output wire [12:0] ld_len,
    output wire [12:0] ld_entry_off,
    output wire        ld_mac_ok,
    output wire [12:0] ld_rb_base,
    // from manifest_gate
    input  wire        ld_done,         // 1-cycle pulse
    input  wire        ld_ok,           // updated with ld_done
    // to boot_verify (ld_done-qualified, never ld_valid)
    output wire        manifest_load_ok,
    output wire        manifest_load_fail
);
    assign ld_start     = load_check_req;
    assign ld_kind      = load_kind;
    assign ld_slot      = load_slot;
    assign ld_len       = load_len;
    assign ld_entry_off = load_entry_off;
    assign ld_mac_ok    = 1'b1;  // req pulses only on MAC match
    assign ld_rb_base   = load_kind ? OVERLAY_BASE : 13'd0;
    assign manifest_load_ok   = ld_done && ld_ok;
    assign manifest_load_fail = ld_done && !ld_ok;
endmodule
`default_nettype wire
