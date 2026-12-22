# Authorization request host-build (separate; not approved)

## Objective
Measure firmware footprint of authz + audit + key-change (T-07 security
blocker) as separate objects at production flags: per-object
.text/.rodata, linker map, worst-case stack, table bytes vs 1,666 B reserve
(FW 14,718 / imem 16,384). Root fact needed before freeze: authz cannot use
CRC-only SPI overlay, so it competes for reserve; no free MMIO window (8/8).

## Budget
Cap exactly 1 host build. No second build without re-approval. Sequenced
after 6A channels / 6B FW-only MMIO / 6C save-engine picks, else it measures
the wrong scope.

## Dependencies
Owner picks 6A/6B/6C (recommendations: declare channels explicitly,
T-07 FW-only no MMIO, HW commit sequencer). DFT/POR picks separate,
fail-closed defaults unchanged.

## Acceptance
Footprint reported with explicit headroom line vs 1,666 B. Sum >1,666 B =
owner picks imem growth / ROM / feature cut; overlay escape barred.
Build failure reported as-is, no silent flag changes. Freeze/A0 not licensed
by a pass.

## Impact
Electrical: none. PPA: zero unless imem growth later chosen (die/SRAM
trade separate). CPA: 1 build cost recorded; headline UNKNOWN.

## Approval wording
"Approve 6A/6B/6C picks as stated + host-build cap1 after picks, gates as
stated. No second build, freeze/A0 HOLD."
