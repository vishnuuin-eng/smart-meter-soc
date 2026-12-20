#!/usr/bin/env python3
"""CP004 stack budget: longest call chains from linked ELF
disassembly (resident + overlay payloads), IRQ nesting added
where interrupts are enabled. Run after build_soc_fw.sh +
build_overlay.sh. Exits nonzero if worst margin < 128 B."""
import glob, subprocess, sys
sys.path.insert(0, 'recovery/cp004_fw')
from stack_frames import analyse, longest
res = analyse('fw/soc_fw.elf')
def chain(root):
    return longest(res, [root])[root]
main_f = chain('main')[0] - chain('service_dlms')[0]
irq = chain('trap_entry')[0]
ovl = {}
for elf in sorted(glob.glob('/tmp/overlay_*.elf')):
    f = analyse(elf)
    for e in [n for n in f if n.endswith('_entry')]:
        ovl[e] = longest(f, [e])[e][0]
nm = subprocess.run(['/usr/lib/llvm-23/bin/llvm-nm', 'fw/soc_fw.elf'],
                    capture_output=True, text=True).stdout
sym = {}
for line in nm.splitlines():
    p = line.split()
    if len(p) == 3:
        sym[p[2]] = int(p[0], 16)
space = sym['__stack_top'] - sym['__bss_end']
print(f"BSS end {sym['__bss_end']:#x} stack_top {sym['__stack_top']:#x} "
      f"overlay_base 0x4b80 stack space {space} B")
print(f"main frame {main_f} B, IRQ nest (trap+ISR) {irq} B, "
      f"overlay_run {res['overlay_run']['frame']} B")
rows = []
def row(name, total):
    rows.append((name, total, space - total))
    print(f"{name:52s} {total:5d} B  margin {space-total:5d} B")
svc = res['service_dlms']['frame']
run = res['overlay_run']['frame']
row('DLMS decipher (main+service+crypto+IRQ)',
    main_f + chain('service_dlms')[0] + irq)
row('DLMS blk_last4 overlay (main+service+run+payload+IRQ)',
    main_f + svc + run + ovl['overlay_blk_last4_entry'] + irq)
row('DLMS sec_persist overlay (main+service+run+payload+IRQ)',
    main_f + svc + run + ovl['overlay_sec_entry'] + irq)
row('state prepare overlay (main+run+payload+IRQ)',
    main_f + run + ovl['overlay_state_prepare_entry'] + irq)
row('state write overlay (main+run+payload+IRQ)',
    main_f + run + ovl['overlay_state_save_entry'] + irq)
row('profile flush overlay (main+run+payload+IRQ)',
    main_f + run + ovl['overlay_flush_entry'] + irq)
row('boot state load (main+boot+run+payload, IRQ OFF)',
    main_f + res['boot_init']['frame'] + run
    + ovl['overlay_state_load_entry'])
row('boot pf_init (main+boot+run+payload, IRQ OFF)',
    main_f + res['boot_init']['frame'] + run
    + ovl['overlay_boot_entry'])
worst = max(r[1] for r in rows)
print(f"worst {worst} B vs space {space} B margin {space-worst} B "
      f"(gate: >=128 B margin)")
sys.exit(0 if space - worst >= 128 else 1)
