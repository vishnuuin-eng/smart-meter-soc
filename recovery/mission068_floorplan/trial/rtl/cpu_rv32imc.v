// RV32IMC multicycle core for the smart-meter SoC (milestone 5f:
// cpu_rv32im + C (compressed) expansion front-end; 5e notes below).
// Extends the proven cpu_rv32i (milestone 5d) with:
//  - M extension: iterative shift-add multiplier + restoring divider
//    (32 cycles/op). PPA rationale: DLMS/tariff arithmetic runs at
//    window rate (2 s), so a serial unit (~hundreds of cells) beats a
//    combinational 32x32 multiplier/divider (thousands of cells) that
//    would dominate the CPU area for near-zero duty cycle.
//  - Machine-mode interrupts: mstatus/mie/mtvec/mscratch/mepc/mcause/
//    mip CSRs, CSRRW/RS/RC (+I forms), MRET, ECALL trap, EBREAK halt.
//    External interrupts: mip[16]=irq_ext[0] (metrology window done),
//    mip[17]=irq_ext[1] (post result valid), mip[18]=irq_ext[2] (RTC alarm,
//    5q), mip[19]=irq_ext[3] (RTC 1 Hz tick, 5q), mip[20]=irq_ext[4]
//    (UART, 5r), mip[21]=irq_ext[5] (SPI, 5s), mip[22]=irq_ext[6]
//    (LCD frame, 5t), mip[23]=irq_ext[7] (relay, 5u),
//    mip[24]=irq_ext[8] (AES done, 5ai),
//    mip[25]=irq_ext[9] (TRNG data/fail, 5al).
//    Priority 16>...>23.
//  - WFI: stalls in S_WFI (sleeping=1 for SoC clock gating) until a
//    mie-enabled interrupt pends; traps if mstatus.MIE, else resumes.
// C extension (5f): 16-bit instructions are expanded to their 32-bit
// equivalents at fetch (instr_len2 steps pc by 2). A 32-bit instruction
// at pc[1]=1 spans two ROM words and takes an extra S_FETCH2 cycle.
// Reserved/FP compressed encodings expand to illegal (opcode 0) -> fault.
// No privilege modes beyond M.
// Bus/imem interface identical to cpu_rv32i so soc_full bridge is reused.
`default_nettype none
module cpu_rv32imc (
    input  wire        clk,
    input  wire        rst_n,
    output wire [31:0] imem_addr,
    input  wire [31:0] imem_rdata,
    output wire [31:0] bus_addr,
    output wire        bus_we,
    output wire        bus_req,     // true load/store strobe, S_MEM only (5r:
                                    // MMIO FIFO pop/push must not see the
                                    // speculative address of other instructions)
    output wire [3:0]  bus_be,
    output wire [31:0] bus_wdata,
    input  wire [31:0] bus_rdata,
    input  wire        bus_ready,
    input  wire [9:0]  irq_ext,     // [0]=window done, [1]=result valid,
                                    // [2]=RTC alarm, [3]=RTC 1 Hz tick (5q),
                                    // [4]=UART (5r), [5]=SPI (5s), [6]=LCD (5t),
                                    // [7]=relay (5u), [8]=AES done (5ai)
    output reg         halted,
    output reg         fault,
    output wire        sleeping
);
    localparam S_FETCH=3'd0, S_EXEC=3'd1, S_MEM=3'd2, S_MULDIV=3'd3,
               S_HALT=3'd4, S_WFI=3'd5, S_FETCH2=3'd6;
    reg [2:0]  state;
    reg [31:0] pc;
    reg [31:0] instr;
    reg        instr_len2;    // current instruction is compressed (16-bit)
    reg        fetch_wait;    // 5z: sync-SRAM imem: 1st FETCH cycle presents
                              // the address, 2nd cycle Q is valid
    reg [15:0] fetch_lo;      // low half of a spanning 32-bit instruction
    reg [31:0] regs [0:31];

    // ---- CSRs (machine mode, minimal) ----
    reg        csr_mie_en;        // mstatus.MIE  (bit 3)
    reg        csr_mpie;          // mstatus.MPIE (bit 7)
    reg [31:0] csr_mie;           // only bits 16-22 wired (5t)
    reg [31:0] csr_mtvec;
    reg [31:0] csr_mscratch;
    reg [31:0] csr_mepc;
    reg [31:0] csr_mcause;
    wire [31:0] mip_val = {6'd0, irq_ext[9], irq_ext[8], irq_ext[7], irq_ext[6], irq_ext[5], irq_ext[4], irq_ext[3], irq_ext[2], irq_ext[1], irq_ext[0], 16'd0};
    wire [31:0] pending = mip_val & csr_mie;
    wire        irq_trap = (pending != 32'd0) && csr_mie_en;
    wire        irq_wake = (pending != 32'd0);
    // priority: 16 window > 17 result > 18 RTC alarm > 19 RTC tick > 20 UART > 21 SPI > 22 LCD
    wire [31:0] irq_cause = pending[16] ? 32'h8000_0010 :
                            pending[17] ? 32'h8000_0011 :
                            pending[18] ? 32'h8000_0012 :
                            pending[19] ? 32'h8000_0013 :
                            pending[20] ? 32'h8000_0014 : 32'h8000_0015;

    assign imem_addr = (state == S_FETCH2) ? pc + 32'd2 : pc;
    assign sleeping  = (state == S_WFI);

    wire [6:0] opcode = instr[6:0];
    wire [4:0] rd     = instr[11:7];
    wire [2:0] funct3 = instr[14:12];
    wire [4:0] rs1    = instr[19:15];
    wire [4:0] rs2    = instr[24:20];
    wire [6:0] funct7 = instr[31:25];

    wire [31:0] rs1_val = (rs1 == 5'd0) ? 32'd0 : regs[rs1];
    wire [31:0] rs2_val = (rs2 == 5'd0) ? 32'd0 : regs[rs2];

    wire [31:0] imm_i = {{20{instr[31]}}, instr[31:20]};
    wire [31:0] imm_s = {{20{instr[31]}}, instr[31:25], instr[11:7]};
    wire [31:0] imm_b = {{19{instr[31]}}, instr[31], instr[7],
                         instr[30:25], instr[11:8], 1'b0};
    wire [31:0] imm_u = {instr[31:12], 12'd0};
    wire [31:0] imm_j = {{11{instr[31]}}, instr[31], instr[19:12],
                         instr[20], instr[30:21], 1'b0};

    wire is_lui    = opcode == 7'b0110111;
    wire is_auipc  = opcode == 7'b0010111;
    wire is_jal    = opcode == 7'b1101111;
    wire is_jalr   = opcode == 7'b1100111;
    wire is_branch = opcode == 7'b1100011;
    wire is_load   = opcode == 7'b0000011;
    wire is_store  = opcode == 7'b0100011;
    wire is_opimm  = opcode == 7'b0010011;
    wire is_op     = opcode == 7'b0110011;
    wire is_system = opcode == 7'b1110011;
    wire is_fence  = opcode == 7'b0001111;
    wire is_m_op   = is_op && (funct7 == 7'b0000001);
    wire is_mul    = is_m_op && (funct3[2] == 1'b0);
    wire is_div    = is_m_op && (funct3[2] == 1'b1);
    // signedness per funct3: MUL/MULH/DIV/REM signed a; MULHSU a signed
    wire mul_a_signed = (funct3 == 3'b001) || (funct3 == 3'b010) || (funct3 == 3'b000);
    wire mul_b_signed = (funct3 == 3'b001) || (funct3 == 3'b000);
    wire div_signed   = (funct3 == 3'b100) || (funct3 == 3'b110);

    // ALU (non-M OP / OP-IMM only; M ops diverted to S_MULDIV)
    wire [31:0] alu_b = is_op ? rs2_val : imm_i;
    reg  [31:0] alu_result;
    always @* begin
        case (funct3)
            3'b000: alu_result = (is_op && funct7[5]) ? rs1_val - alu_b
                                                      : rs1_val + alu_b;
            3'b001: alu_result = rs1_val << alu_b[4:0];
            3'b010: alu_result = ($signed(rs1_val) < $signed(alu_b)) ? 32'd1 : 32'd0;
            3'b011: alu_result = (rs1_val < alu_b) ? 32'd1 : 32'd0;
            3'b100: alu_result = rs1_val ^ alu_b;
            3'b101: begin // shift right: ternary would unsign the >>> (iverilog)
                if (funct7[5]) alu_result = $signed(rs1_val) >>> alu_b[4:0];
                else           alu_result = rs1_val >> alu_b[4:0];
            end
            3'b110: alu_result = rs1_val | alu_b;
            3'b111: alu_result = rs1_val & alu_b;
            default: alu_result = 32'd0;
        endcase
    end

    reg branch_taken;
    always @* begin
        case (funct3)
            3'b000: branch_taken = rs1_val == rs2_val;
            3'b001: branch_taken = rs1_val != rs2_val;
            3'b100: branch_taken = $signed(rs1_val) < $signed(rs2_val);
            3'b101: branch_taken = $signed(rs1_val) >= $signed(rs2_val);
            3'b110: branch_taken = rs1_val < rs2_val;
            3'b111: branch_taken = rs1_val >= rs2_val;
            default: branch_taken = 1'b0;
        endcase
    end

    wire [31:0] mem_addr = rs1_val + (is_store ? imm_s : imm_i);
    assign bus_addr  = mem_addr;
    assign bus_we    = (state == S_MEM) && is_store;
    assign bus_req   = (state == S_MEM) && (is_load || is_store);
    assign bus_wdata = rs2_val << (8 * mem_addr[1:0]);
    assign bus_be    = (funct3 == 3'b000) ? (4'b0001 << mem_addr[1:0]) :
                       (funct3 == 3'b001) ? (4'b0011 << mem_addr[1:0]) :
                                            4'b1111;

    wire [31:0] load_shifted = bus_rdata >> (8 * mem_addr[1:0]);
    reg  [31:0] load_data;
    always @* begin
        case (funct3)
            3'b000: load_data = {{24{load_shifted[7]}}, load_shifted[7:0]};
            3'b001: load_data = {{16{load_shifted[15]}}, load_shifted[15:0]};
            3'b100: load_data = {24'd0, load_shifted[7:0]};
            3'b101: load_data = {16'd0, load_shifted[15:0]};
            default: load_data = load_shifted;
        endcase
    end

    wire writes_rd = is_lui || is_auipc || is_jal || is_jalr ||
                     is_opimm || (is_op && !is_m_op) || is_load || is_system_csr;
    wire [31:0] wb_data;
    assign wb_data = is_lui ? imm_u :
                     is_auipc ? pc + imm_u :
                     (is_jal || is_jalr) ? pc + seq_len :
                     is_load ? load_data :
                     is_system_csr ? csr_rdata : alu_result;

    wire [31:0] next_pc = is_jal ? pc + imm_j :
                          is_jalr ? (rs1_val + imm_i) & ~32'd1 :
                          (is_branch && branch_taken) ? pc + imm_b :
                          pc + seq_len;


    // ---- C (compressed) expansion (milestone 5f) ----
    // fetch_half is the 16-bit instruction at pc (pc[1] selects the
    // half of the fetched ROM word). Reserved/FP encodings expand to
    // 32'd0 (illegal opcode) and fault in S_EXEC via `known`.
    wire [15:0] fetch_half = pc[1] ? imem_rdata[31:16] : imem_rdata[15:0];
    wire        fetch_is_comp = (fetch_half[1:0] != 2'b11);
    wire [31:0] seq_len = instr_len2 ? 32'd2 : 32'd4;

    function [31:0] expand_c;
        input [15:0] c;
        reg [4:0]  rdp;    // prime reg x8-x15 from bits[4:2]
        reg [4:0]  rs1p;   // prime reg x8-x15 from bits[9:7]
        reg [31:0] off;    // CJ/CB offset, sign-extended, bit0=0
        reg [11:0] uimm;   // load/store byte offset
        reg [11:0] imm6s;  // 6-bit signed immediate as I-type field
        begin
            rdp   = {2'b01, c[4:2]};
            rs1p  = {2'b01, c[9:7]};
            imm6s = {{7{c[12]}}, c[6:2]};
            off   = 32'd0;
            uimm  = 12'd0;
            expand_c = 32'd0;
            case (c[1:0])
            2'b00: begin
                case (c[15:13])
                3'b000: begin // C.ADDI4SPN rd', sp, nzimm
                    uimm = {2'b00, c[10:7], c[12:11], c[5], c[6], 2'b00};
                    if (uimm != 12'd0)
                        expand_c = {uimm, 5'd2, 3'b000, rdp, 7'b0010011};
                end
                3'b010: begin // C.LW rd', uimm(rs1')
                    uimm = {5'b00000, c[5], c[12:10], c[6], 2'b00};
                    expand_c = {uimm, rs1p, 3'b010, rdp, 7'b0000011};
                end
                3'b100: begin // C.SUB/XOR/OR/AND rd', rs2'
                    case (c[11:10])
                    2'b00: expand_c = {7'b0100000, rdp, rs1p, 3'b000, rs1p, 7'b0110011};
                    2'b01: expand_c = {7'b0000000, rdp, rs1p, 3'b100, rs1p, 7'b0110011};
                    2'b10: expand_c = {7'b0000000, rdp, rs1p, 3'b110, rs1p, 7'b0110011};
                    default: expand_c = {7'b0000000, rdp, rs1p, 3'b111, rs1p, 7'b0110011};
                    endcase
                end
                3'b110: begin // C.SW uimm(rs1'), rs2' (CL offsets as C.LW)
                    uimm = {5'b00000, c[5], c[12:10], c[6], 2'b00};
                    expand_c = {uimm[11:5], rdp, rs1p, 3'b010, uimm[4:0], 7'b0100011};
                end
                default: ; // 001 FLD, 011 FLW, 101 reserved, 111 SD: illegal on RV32
                endcase
            end
            2'b01: begin
                case (c[15:13])
                3'b000: // C.ADDI / C.NOP
                    expand_c = {imm6s, c[11:7], 3'b000, c[11:7], 7'b0010011};
                3'b001: begin // C.JAL offset (RV32)
                    off = {{20{c[12]}}, c[12], c[8], c[10:9], c[6], c[7],
                           c[2], c[11], c[5:3], 1'b0};
                    expand_c = {off[20], off[10:1], off[11], off[19:12],
                                5'd1, 7'b1101111};
                end
                3'b010: // C.LI rd, imm6
                    expand_c = {imm6s, 5'd0, 3'b000, c[11:7], 7'b0010011};
                3'b011: begin
                    if (c[11:7] == 5'd2) // C.ADDI16SP: imm[9:4] =
                        // {c[12], c[4:3], c[5], c[2], c[6]} (5y fix:
                        // field order was scrambled, so addi sp,-64
                        // executed as -288 and +64 as +32 -- every
                        // trap leaked 256 B of stack)
                        expand_c = {{2{c[12]}}, c[12], c[4], c[3], c[5],
                                    c[2], c[6], 4'b0000,
                                    5'd2, 3'b000, 5'd2, 7'b0010011};
                    else if ({c[12], c[6:2]} != 6'd0) // C.LUI rd, imm
                        expand_c = {{15{c[12]}}, c[6:2], c[11:7], 7'b0110111};
                end
                3'b100: begin
                    case (c[11:10])
                    2'b00: if (!c[12]) // C.SRLI rd', shamt
                        expand_c = {7'b0000000, c[6:2], rs1p, 3'b101, rs1p, 7'b0010011};
                    2'b01: if (!c[12]) // C.SRAI rd', shamt
                        expand_c = {7'b0100000, c[6:2], rs1p, 3'b101, rs1p, 7'b0010011};
                    2'b10: // C.ANDI rd', imm6
                        expand_c = {imm6s, rs1p, 3'b111, rs1p, 7'b0010011};
                    default: if (!c[12]) begin // C.SUB/XOR/OR/AND rd', rs2'
                        case (c[6:5])
                        2'b00: expand_c = {7'b0100000, rdp, rs1p, 3'b000, rs1p, 7'b0110011};
                        2'b01: expand_c = {7'b0000000, rdp, rs1p, 3'b100, rs1p, 7'b0110011};
                        2'b10: expand_c = {7'b0000000, rdp, rs1p, 3'b110, rs1p, 7'b0110011};
                        default: expand_c = {7'b0000000, rdp, rs1p, 3'b111, rs1p, 7'b0110011};
                        endcase
                    end
                    endcase
                end
                3'b101: begin // C.J offset
                    off = {{20{c[12]}}, c[12], c[8], c[10:9], c[6], c[7],
                           c[2], c[11], c[5:3], 1'b0};
                    expand_c = {off[20], off[10:1], off[11], off[19:12],
                                5'd0, 7'b1101111};
                end
                3'b110, 3'b111: begin // C.BEQZ/C.BNEZ rs1', offset
                    off = {{23{c[12]}}, c[12], c[6:5], c[2], c[11:10],
                           c[4:3], 1'b0};
                    expand_c = {off[12], off[10:5], 5'd0, rs1p,
                                (c[15:13] == 3'b110) ? 3'b000 : 3'b001,
                                off[4:1], off[11], 7'b1100011};
                end
                default: ;
                endcase
            end
            2'b10: begin
                case (c[15:13])
                3'b000: if (!c[12]) // C.SLLI rd, shamt
                    expand_c = {7'b0000000, c[6:2], c[11:7], 3'b001, c[11:7], 7'b0010011};
                3'b010: begin // C.LWSP rd, uimm(sp)
                    uimm = {4'b0000, c[3:2], c[12], c[6:4], 2'b00};
                    if (c[11:7] != 5'd0)
                        expand_c = {uimm, 5'd2, 3'b010, c[11:7], 7'b0000011};
                end
                3'b100: begin
                    if (!c[12]) begin
                        if (c[6:2] == 5'd0) begin // C.JR rs1
                            if (c[11:7] != 5'd0)
                                expand_c = {12'b0, c[11:7], 3'b000, 5'd0, 7'b1100111};
                        end else // C.MV rd, rs2
                            expand_c = {7'b0000000, c[6:2], 5'd0, 3'b000, c[11:7], 7'b0110011};
                    end else if (c[11:7] == 5'd0 && c[6:2] == 5'd0) begin
                        expand_c = 32'h00100073; // C.EBREAK (0x9002)
                    end else begin
                        if (c[6:2] == 5'd0) begin // C.JALR rs1
                            expand_c = {12'b0, c[11:7], 3'b000, 5'd1, 7'b1100111};
                        end else // C.ADD rd, rd, rs2
                            expand_c = {7'b0000000, c[6:2], c[11:7], 3'b000, c[11:7], 7'b0110011};
                    end
                end
                3'b110: begin // C.SWSP rs2, uimm(sp)
                    uimm = {4'b0000, c[8:7], c[12:9], 2'b00};
                    expand_c = {uimm[11:5], c[6:2], 5'd2, 3'b010, uimm[4:0], 7'b0100011};
                end
                3'b111: begin // C.SW uimm(rs1'), rs2'
                    uimm = {5'b00000, c[5], c[12:10], c[6], 2'b00};
                    expand_c = {uimm[11:5], rdp, rs1p, 3'b010, uimm[4:0], 7'b0100011};
                end
                default: ;
                endcase
            end
            default: ;
            endcase
        end
    endfunction

    // ---- SYSTEM decode ----
    wire [11:0] csr_addr = instr[31:20];
    wire is_system_csr = is_system && (funct3 != 3'b000);
    wire is_mret  = is_system && (funct3 == 3'b000) && (csr_addr == 12'h302);
    wire is_wfi   = is_system && (funct3 == 3'b000) && (csr_addr == 12'h105);
    wire is_ecall = is_system && (funct3 == 3'b000) && (csr_addr == 12'h000);
    wire is_ebreak= is_system && (funct3 == 3'b000) && (csr_addr == 12'h001);

    reg [31:0] csr_rdata;
    always @* begin
        case (csr_addr)
            12'h300: csr_rdata = {24'd0, csr_mpie, 3'd0, csr_mie_en, 3'd0}; // mstatus (MPIE=7, MIE=3; 5y readback fix)
            12'h304: csr_rdata = csr_mie;
            12'h305: csr_rdata = csr_mtvec;
            12'h340: csr_rdata = csr_mscratch;
            12'h341: csr_rdata = csr_mepc;
            12'h342: csr_rdata = csr_mcause;
            12'h344: csr_rdata = mip_val;
            default: csr_rdata = 32'd0;
        endcase
    end
    wire [31:0] csr_src = funct3[2] ? {27'd0, rs1} : rs1_val;
    reg [31:0] csr_new;
    always @* begin
        case (funct3[1:0])
            2'b01: csr_new = csr_src;                       // RW / RW-I
            2'b10: csr_new = csr_rdata | csr_src;           // RS / RS-I
            2'b11: csr_new = csr_rdata & ~csr_src;          // RC / RC-I
            default: csr_new = csr_rdata;
        endcase
    end

    wire known = is_lui || is_auipc || is_jal || is_jalr || is_branch ||
                 is_load || is_store || is_opimm || is_op || is_system ||
                 is_fence;

    // ---- iterative M extension datapath ----
    reg [63:0] md_mcand;      // multiplier: magnitude a, shifted left (64b!)
    reg [31:0] md_mplier;     // multiplier: b, shifted right
    reg [63:0] md_prod;       // unsigned product accumulator
    reg [31:0] md_dividend;   // divider: dividend magnitude, shifted left
    reg [31:0] md_divisor;    // divider: divisor magnitude
    reg [31:0] md_quot;       // divider quotient, shifted left
    reg [32:0] md_rem;        // divider remainder
    reg [5:0]  md_cnt;
    reg        md_neg;        // mul: negate product (high); div: negate quot
    reg        md_neg_rem;    // div: negate remainder
    reg        md_div0;
    reg [2:0]  md_funct3;
    reg [4:0]  md_rd;

    function [31:0] abs32(input [31:0] v, input neg);
        abs32 = neg ? (~v + 32'd1) : v;
    endfunction

    // one mul iteration (combinational view of next state)
    wire [63:0] mul_prod_next = md_mplier[0] ? md_prod + md_mcand
                                             : md_prod;
    wire [63:0] mul_prod_corr = md_neg ? (~mul_prod_next + 64'd1) : mul_prod_next;
    // one div iteration
    wire [32:0] div_rem_shift = {md_rem[31:0], md_dividend[31]};
    wire        div_ge = div_rem_shift >= {1'b0, md_divisor};
    wire [32:0] div_rem_next = div_ge ? div_rem_shift - {1'b0, md_divisor}
                                      : div_rem_shift;
    wire [31:0] div_quot_next = {md_quot[30:0], div_ge};

    reg [31:0] md_result;
    always @* begin
        if (md_funct3[2] == 1'b0) begin // MUL family (uses final prod)
            case (md_funct3)
                3'b000: md_result = mul_prod_corr[31:0];
                default: md_result = mul_prod_corr[63:32]; // MULH/MULHSU/MULHU
            endcase
        end else if (md_div0) begin
            md_result = md_funct3[1] ? 32'd0 : 32'hFFFF_FFFF; // REM:0 DIV:-1
        end else if (md_funct3[1] == 1'b0) begin // DIV/DIVU
            md_result = md_neg ? (~div_quot_next + 32'd1) : div_quot_next;
        end else begin // REM/REMU
            md_result = md_neg_rem ? (~div_rem_next[31:0] + 32'd1)
                                   : div_rem_next[31:0];
        end
    end

    integer i;
    always @(posedge clk) begin
        if (!rst_n) begin
            state <= S_FETCH; pc <= 32'd0; instr <= 32'd0;
            instr_len2 <= 1'b0; fetch_lo <= 16'd0; fetch_wait <= 1'b0;
            halted <= 1'b0; fault <= 1'b0;
            csr_mie_en <= 1'b0; csr_mpie <= 1'b0;
            csr_mie <= 32'd0; csr_mtvec <= 32'd0; csr_mscratch <= 32'd0;
            csr_mepc <= 32'd0; csr_mcause <= 32'd0;
            md_mcand <= 0; md_mplier <= 0; md_prod <= 0;
            md_dividend <= 0; md_divisor <= 0; md_quot <= 0; md_rem <= 0;
            md_cnt <= 0; md_neg <= 0; md_neg_rem <= 0; md_div0 <= 0;
            md_funct3 <= 0; md_rd <= 0;
            for (i = 0; i < 32; i = i + 1) regs[i] <= 32'd0;
        end else begin
            case (state)
                S_FETCH: begin
                    if (!fetch_wait) begin
                        fetch_wait <= 1'b1;   // address cycle (sync imem)
                    end else if (irq_trap) begin
                        fetch_wait <= 1'b0;
                        csr_mepc <= pc;
                        csr_mcause <= irq_cause;
                        csr_mpie <= csr_mie_en;
                        csr_mie_en <= 1'b0;
                        pc <= csr_mtvec & ~32'd3;
                        state <= S_FETCH;
                    end else if (fetch_is_comp) begin
                        instr <= expand_c(fetch_half);
                        instr_len2 <= 1'b1;
                        fetch_wait <= 1'b0;
                        state <= S_EXEC;
                    end else if (pc[1]) begin
                        // 32-bit instruction spanning two ROM words
                        fetch_lo <= fetch_half;
                        fetch_wait <= 1'b0;
                        state <= S_FETCH2;
                    end else begin
                        instr <= imem_rdata;
                        instr_len2 <= 1'b0;
                        fetch_wait <= 1'b0;
                        state <= S_EXEC;
                    end
                end
                S_FETCH2: begin
                    if (!fetch_wait) begin
                        fetch_wait <= 1'b1;   // address cycle (pc+2)
                    end else if (irq_trap) begin
                        fetch_wait <= 1'b0;
                        csr_mepc <= pc;
                        csr_mcause <= irq_cause;
                        csr_mpie <= csr_mie_en;
                        csr_mie_en <= 1'b0;
                        pc <= csr_mtvec & ~32'd3;
                        state <= S_FETCH;
                    end else begin
                        instr <= {imem_rdata[15:0], fetch_lo};
                        instr_len2 <= 1'b0;
                        fetch_wait <= 1'b0;
                        state <= S_EXEC;
                    end
                end
                S_EXEC: begin
                    if (!known) begin
                        fault <= 1'b1; halted <= 1'b1; state <= S_HALT;
                    end else if (is_m_op) begin
                        // latch magnitudes + sign flags, start iteration
                        md_funct3 <= funct3;
                        md_rd <= rd;
                        md_cnt <= 6'd32;
                        md_div0 <= (rs2_val == 32'd0);
                        if (is_mul) begin
                            md_mcand <= {32'd0, abs32(rs1_val, mul_a_signed && rs1_val[31])};
                            md_mplier <= abs32(rs2_val, mul_b_signed && rs2_val[31]);
                            md_prod <= 64'd0;
                            md_neg <= (funct3 == 3'b001) ? (rs1_val[31] ^ rs2_val[31]) :
                                      (funct3 == 3'b010) ? rs1_val[31] :
                                      (funct3 == 3'b000) ? (rs1_val[31] ^ rs2_val[31]) : 1'b0;
                            md_neg_rem <= 1'b0;
                        end else begin
                            md_dividend <= abs32(rs1_val, div_signed && rs1_val[31]);
                            md_divisor  <= abs32(rs2_val, div_signed && rs2_val[31]);
                            md_quot <= 32'd0; md_rem <= 33'd0;
                            md_neg <= div_signed && (rs1_val[31] ^ rs2_val[31]);
                            md_neg_rem <= div_signed && rs1_val[31];
                        end
                        state <= S_MULDIV;
                    end else if (is_wfi) begin
                        pc <= pc + seq_len;
                        state <= S_WFI;
                    end else if (is_mret) begin
                        pc <= csr_mepc;
                        csr_mie_en <= csr_mpie;
                        csr_mpie <= 1'b1;
                        state <= S_FETCH;
                    end else if (is_ecall) begin
                        csr_mepc <= pc;
                        csr_mcause <= 32'd11;
                        csr_mpie <= csr_mie_en;
                        csr_mie_en <= 1'b0;
                        pc <= csr_mtvec & ~32'd3;
                        state <= S_FETCH;
                    end else if (is_ebreak) begin
                        halted <= 1'b1; state <= S_HALT;
                    end else if (is_system) begin
                        // CSR access (unknown CSRs read 0 / writes dropped)
                        if (is_system_csr && rd != 5'd0) regs[rd] <= csr_rdata;
                        case (csr_addr)
                            12'h300: begin csr_mie_en <= csr_new[3]; csr_mpie <= csr_new[7]; end
                            12'h304: csr_mie <= csr_new;
                            12'h305: csr_mtvec <= csr_new;
                            12'h340: csr_mscratch <= csr_new;
                            12'h341: csr_mepc <= csr_new;
                            12'h342: csr_mcause <= csr_new;
                            default: ;
                        endcase
                        pc <= pc + seq_len;
                        state <= S_FETCH;
                    end else if (is_load || is_store) begin
                        state <= S_MEM;
                    end else begin
                        if (writes_rd && rd != 5'd0) regs[rd] <= wb_data;
                        pc <= next_pc;
                        state <= S_FETCH;
                    end
                end
                S_MEM: begin
                    if (bus_ready) begin
                        if (is_load && rd != 5'd0) regs[rd] <= wb_data;
                        pc <= pc + seq_len;
                        state <= S_FETCH;
                    end
                end
                S_MULDIV: begin
                    if (md_cnt == 6'd1) begin
                        if (md_rd != 5'd0) regs[md_rd] <= md_result;
                        pc <= pc + seq_len;
                        state <= S_FETCH;
                    end else begin
                        md_cnt <= md_cnt - 6'd1;
                        if (md_funct3[2] == 1'b0) begin
                            md_prod <= mul_prod_next;
                            md_mcand <= {md_mcand[62:0], 1'b0};
                            md_mplier <= {1'b0, md_mplier[31:1]};
                        end else begin
                            md_rem <= div_rem_next;
                            md_dividend <= {md_dividend[30:0], 1'b0};
                            md_quot <= div_quot_next;
                        end
                    end
                end
                S_WFI: begin
                    if (irq_wake) begin
                        if (csr_mie_en) begin
                            csr_mepc <= pc;
                            csr_mcause <= irq_cause;
                            csr_mpie <= csr_mie_en;
                            csr_mie_en <= 1'b0;
                            pc <= csr_mtvec & ~32'd3;
                        end
                        state <= S_FETCH;
                    end
                end
                default: state <= S_HALT;
            endcase
        end
    end
endmodule
`default_nettype wire
