// Full smart-meter SoC top (milestone 5d): RV32I CPU (cpu_rv32i, the
// proven multicycle core from the TT RISC-V+GPU project) + bus bridge
// + soc_top metrology MMIO + imem ROM + dmem SRAM.
//
// Memory map (data):
//   0x0000_1000 .. 0x0000_1FFF  dmem SRAM 4 KB (word addr [11:2])
//   0x4000_0000 .. 0x4000_00FF  metrology MMIO (soc_top, fw/meter_regs.h)
// Instruction fetch: separate async ROM port at pc[11:2] (4 KB), pc
// starts at 0. Link ROM base accordingly (test program is position
// independent except for the absolute MMIO/SRAM bases it loads).
//
// Bridge notes:
// - cpu_rv32i is zero-wait-state here: bus_ready tied 1, dmem async
//   read, soc_top MMIO read is combinational, writes land on the
//   S_MEM posedge. MMIO req is gated by an actual load/store address
//   (bus_be != 0) so fetch/EXEC cycles do not disturb soc_top.
// - MMIO writes are full-word (soc_top ignores byte enables); firmware
//   uses 32-bit accesses only. Sub-word MMIO accesses are a TODO.
// - No interrupt input yet: cpu_rv32i has no IRQ port. Firmware polls
//   STATUS.done (as the skeleton's spin does). WFI/interrupts are the
//   next CPU step; polling at window rate (2 s) costs negligible power
//   vs the 16 MHz burst budget in SOC_PLAN.md, but is not the end state.
//
// Clock gating (PPA): soc_top already gates the DSP chain with
// ctrl_enable. The CPU clock is NOT gated in WFI yet (no WFI); it runs
// the poll loop. Gate with the window IRQ once interrupts land.
`default_nettype none
module soc_full #(
    parameter WINDOW  = 12800,
    parameter USE_CIC = 0
) (
    input  wire        clk,
    input  wire        rst_n,
    // decimated-sample inputs (USE_CIC=0)
    input  wire        sample_valid,
    input  wire signed [17:0] v_sample,
    input  wire signed [17:0] i_sample,
    input  wire signed [17:0] in_sample,
    // sigma-delta bitstream inputs (USE_CIC=1)
    input  wire        v_bit,
    input  wire        i_bit,
    input  wire        in_bit,
    // status
    output wire        irq_window,
    output wire        irq_result,
    output wire        cpu_halted,
    output wire        cpu_fault
);
    // ---- CPU ----
    wire [31:0] imem_addr, bus_addr, bus_wdata, bus_rdata;
    wire        bus_we;
    wire [3:0]  bus_be;

    wire [31:0] imem_rdata;
    imem_rom u_imem (.clk(clk), .addr(imem_addr[11:2]), .rdata(imem_rdata));

    // ---- address decode ----
    wire is_mmio = (bus_addr[31:28] == 4'h4);
    wire is_dmem = (bus_addr[31:13] == 19'd0) && bus_addr[12]; // 0x1000-0x1FFF
    wire mem_active = (bus_be != 4'b0000);   // load/store in flight

    // ---- dmem ----
    wire [31:0] dmem_rdata;
    dmem_ram u_dmem (
        .clk(clk), .addr(bus_addr[11:2]),
        .be(bus_be), .wdata(bus_wdata),
        .we(bus_we && is_dmem), .rdata(dmem_rdata));

    // ---- metrology MMIO (soc_top) ----
    wire [31:0] mmio_rdata;
    soc_top #(.WINDOW(WINDOW), .USE_CIC(USE_CIC)) u_meter (
        .clk(clk), .rst_n(rst_n),
        .sample_valid(sample_valid), .v_sample(v_sample),
        .i_sample(i_sample), .in_sample(in_sample),
        .v_bit(v_bit), .i_bit(i_bit), .in_bit(in_bit),
        .bus_req(mem_active && is_mmio),
        .bus_we(bus_we && is_mmio),
        .bus_addr(bus_addr[7:0]),
        .bus_wdata(bus_wdata),
        .bus_rdata(mmio_rdata),
        .irq_window(irq_window), .irq_result(irq_result),
        .dbg_sample_valid());

    assign bus_rdata = is_mmio ? mmio_rdata :
                       is_dmem ? dmem_rdata : 32'hDEADBEEF;

    cpu_rv32i u_cpu (
        .clk(clk), .rst_n(rst_n),
        .imem_addr(imem_addr), .imem_rdata(imem_rdata),
        .bus_addr(bus_addr), .bus_we(bus_we), .bus_be(bus_be),
        .bus_wdata(bus_wdata), .bus_rdata(bus_rdata),
        .bus_ready(1'b1),
        .halted(cpu_halted), .fault(cpu_fault));
endmodule
`default_nettype wire
