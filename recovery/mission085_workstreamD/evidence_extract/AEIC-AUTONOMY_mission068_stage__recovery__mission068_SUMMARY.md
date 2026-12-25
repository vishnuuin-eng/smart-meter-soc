# Mission 068 + 068R redirect — architecture comparison, production HOLD
2026-12-25. Owner questioned architecture; mux-CGA optimisation PAUSED. No block closed, no production approval.

## Partial Mission068 (preserved, incomplete)
- Layout slice complete: L-partition shelf redesign, drawn west chain 560.7x191.1um (-118um width), frame+fill foundry DRC 0, core 13 density-only, LVS match, RC PEX 270 nets; geometry S2/S4 PASS, S1/S3 FAIL; settling FAIL retained. See mission068_layout/SUMMARY.md
- CGA two-stage Miller + BG trim slices stopped by redirect before completion: partial decks/results preserved locally mission068_cga (575 files) / mission068_bg (636 files), hashes in EXCLUDED_MANIFEST_068.json, NO verdict claimed.

## 068R architecture: mux+16KB vs parallel+8KB
- Verified pnr/config.yaml: 20 SRAM macros (16 imem+4 dmem), macro 301.30x515.81um=155,414um2, SRAM total 3,108,271um2. Halving imem saves 8 macros=1,243,308um2.
- Parallel deltas vs mux: cap-share +134k, CT +167k, CCIA +240.5k, baseline +1,000,673um2 — all net area-positive vs imem saving; AFE keepout 1.2-1.5mm2 break-even ~1.57mm2.
- FW rebuilt pinned clang/lld 23.1.8: 14,718B byte-identical. 4KB resident must-stay est 3.3-3.9KB fits only with HDLC+auth non-resident, reserve likely broken; resident auth-verify -> 4.8-5.0KB FAIL. Non-resident auth cannot authenticate own fill; CRC-only/plaintext FAIL both options. Security closure decision must precede partition.
- Recommend B-overlay over B-cache (existing loader, deterministic 4KB load 6.6ms@5MHz; cache tags 73-98k est + coherence/flush + per-line auth harder). DLMS deadlines unspecified in-tree: owner input.
- Trial floorplan: geometry overlaps=0 all variants; 1.20mm2 FAIL baseline parallel (-68.6k), 1.35 tight +81.3k, 1.50 +231.1k. Actual LibreLane @1.5mm2 synthesis->placement->CTS->global route done 11.5min: density 0.460 vs current 0.47, GRT congestion 3, wirelength -11.6%, STA tt WNS/TNS 0; DRT not run, convergence unproven. Power parallel +2.8..3.6mW est vs mux.
- Verdict: silicon area/density NOT blocker for parallel; binding costs firmware partition + security + power. Decision owner: A mux (CGA crosstalk unsolved) vs B parallel+overlay (FW/security rework).

## Production gates
mission068_gates/: ~48-feature spec list, 40-row traceability/gap register (IS 16444/13779/15959 licensed docs to procure, tender owner input, no limits invented), security review gate, gates G1-G10. No production until spec freeze vs licensed standards+tender and independent security review pass.
