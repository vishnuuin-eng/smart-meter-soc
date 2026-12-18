# C-extension battery for cpu_rv32imc (milestone 5f), assembled with the
# real RISC-V GAS assembler (-march=rv32imc). Results stored to SRAM
# @0x1000+4*i (i = case index), ends in c.ebreak. fw/cpu_c_prog.py
# builds tb/cpu_c.hex + tb/cpu_m_expected-style tb/cpu_c_expected.vh.
# Case 9 uses a hand-encoded C.SUB (quadrant 0); objdump shows it
# disassembles as c.sub, cross-checking the encoding.
	.option rvc
	.globl _start
_start:
	li x31, 0x1000		# SRAM base

	# 0: c.li + c.addi  -> -2
	c.li a0, -5
	c.addi a0, 3
	sw a0, 0(x31)

	# 1: c.mv + c.add -> 14
	c.li a1, 7
	c.mv a2, a1
	c.add a2, a1
	sw a2, 4(x31)

	# 2: c.slli + c.srli -> 200
	li a0, 100
	c.slli a0, 2
	c.srli a0, 1
	sw a0, 8(x31)

	# 3: c.srai -> -32
	li a0, -256
	c.srai a0, 3
	sw a0, 12(x31)

	# 4: c.andi -> 60 & 24 = 24
	li a0, 60
	c.andi a0, 24
	sw a0, 16(x31)

	# 5-8: c.sub/xor/or/and on prime regs s0,s1 (50,20)
	li s0, 50
	c.li s1, 20
	c.sub s0, s1
	sw s0, 20(x31)
	li s0, 50
	c.xor s0, s1
	sw s0, 24(x31)
	li s0, 50
	c.or s0, s1
	sw s0, 28(x31)
	li s0, 50
	c.and s0, s1
	sw s0, 32(x31)

	# 9: quadrant-0 c.sub a0,a1 (hand-encoded .2byte 0x810C), 50-20=30
	li a0, 50
	c.li a1, 20
	.2byte 0x810C
	sw a0, 36(x31)

	# 10: c.lui -> 5 << 12 = 0x5000
	c.lui a0, 5
	sw a0, 40(x31)

	# 11: c.addi16sp + c.swsp/c.lwsp -> 77
	li sp, 0x1800
	c.addi16sp sp, -64  # 5y: -64 not -16 (field-order bug was invisible at +-16)
	li a0, 77
	c.swsp a0, 0(sp)
	c.lwsp a1, 0(sp)
	sw a1, 44(x31)
	c.addi16sp sp, 64

	# 12: c.addi4spn a0, sp, 32 -> 0x1820
	c.addi4spn a0, sp, 32
	sw a0, 48(x31)

	# 13: c.sw/c.lw prime regs, 8(a3) -> 99
	li a3, 0x1800
	li a1, 99
	c.sw a1, 8(a3)
	c.lw a2, 8(a3)
	sw a2, 52(x31)

	# 14: c.bnez loop, sum 1..10 -> 55
	c.li a0, 0
	c.li a1, 10
1:	c.add a0, a1
	c.addi a1, -1
	c.bnez a1, 1b
	sw a0, 56(x31)

	# 15: c.beqz skip -> 1
	c.li a0, 1
	c.li a1, 0
	c.beqz a1, 2f
	c.li a0, 2
2:	sw a0, 60(x31)

	# 16: c.j forward -> 3
	c.li a0, 3
	c.j 3f
	c.li a0, 4
3:	sw a0, 64(x31)

	# 17: c.jal call -> 42
	c.li a0, 0
	c.jal func
	sw a0, 68(x31)

	# 18: c.jalr call -> 22
	la a3, func2
	c.jalr a3
	sw a0, 72(x31)

	# 19: 32-bit instruction at pc[1]=1 (spanning fetch), -> 0x124
	c.nop
	c.nop
	.option norvc
	li a0, 0x123
	.option rvc
	c.addi a0, 1
	sw a0, 76(x31)

	# 20: 32-bit mul (M ext, uncompressed) -> 42
	c.li a0, 6
	c.li a1, 7
	mul a0, a0, a1
	sw a0, 80(x31)

	c.ebreak

func:
	c.li a0, 21
	c.add a0, a0
	c.jr ra

func2:
	c.li a0, 11
	c.slli a0, 1
	c.jr ra
