# Smart-meter backlog dependency graph + critical path (2026-12-21)

Nodes from DEFECT_REGISTER (D-*), TASK_QUEUE (C1–C8/T*), approval
ledger (A*). [O]=owner-gated, [L]=live budget, [P]=prep authorized,
[X]=external. Arrows: A -> B means B cannot close before A.

## Graph (text)
```
[O] A4 flicker policy ──> [O] C4 chop/AZ arch ──> ADC SNDR claim (D-30)
[O] A5 amplitude/spec freeze (D-17) ─────────────> ADC qual gate
[O] A1 F5 adoption ──> [L] C1 regulated bias ──> Rnb-tol closure
        │                     └───────────────> AFE bias freeze
        ├─> OTA layout/PEX (C5) ─> analog signoff (D-04 closed prims)
        └─> switches D-27 [P contract] ─> AFE integration
comparator noise [P] ─┐
supply PSRR D-31 [P] ─┼─> AFE error budget ─> SNDR margin claim
bandgap/bias PSRR ────┘
[O] A2 RTL freeze sign ─> [L] A0 routing 240m ─> DRT converge (D-02)
        │                        └─> resynth current netlist (D-25)
        ├─> STA/DRC/LVS ─> PDN/PSM (D-11) ─> EM/IR+DFM ─> digital signoff
        └─> [O] A3 KLayout install ─> KLayout DRC (else Magic-only path)
FW: creep-Q D-28 [P], overlay auth D-20/D-29 [O security],
    power-fail trigger D-24, cal persistence done (D-15 closed),
    stack D-21 closed, HPF D-22/23 closed
[X] A6 licensed standards ─> numeric limits (D-06) ─> R-EN/spec
    disposition (D-16) ─> BIS type-test readiness (no claim yet)
[X] sensor data ─> phase/gain cal budget (D-07) ─> accuracy claim
[O] key provisioning/OTP (D-09) ─> production security
AEIC: C2 router wiring [P] ─> C7 live holdout [L] ─> G0 [O]
      py3.13 rerun [O/X] ─> RD-011B sign-off ─> RD-012 [O, HOLD]
C8 orchestration ─> checkpoint manifest (this package)
```

## Critical paths (longest owner-gated chains)
1. **Analog closure:** A1 adoption → C1 regulated bias [L] → AFE
   bias freeze → OTA layout/PEX → analog signoff. Parallel feeders
   D-27 switches, comparator noise, D-31 PSRR must land before the
   AFE error budget can support any SNDR margin claim; A4/C4
   flicker chain gates the fnoicor=1 claim independently — sizing
   cannot close it (PPA-implausible, Day1 evidence).
2. **Digital closure:** A2 freeze signing → A0 (240 min cap,
   DRT ≤2 iters, early-stop) → convergence to 0 violations
   (preserved 259@iter4; 231 UNVERIFIED, do not cite) → STA/DRC/
   LVS/PDN. A3 KLayout is a side branch (Magic path exists).
   Nothing digital can start live before A2; prep (dry-run
   re-verification, EM/IR+DFM checklists) is authorized now.
3. **Compliance/spec:** A6 licensed texts → D-06 numeric limits →
   D-16/D-17 dispositions → type-test readiness. Longest external
   lead time; procurement decision is the only owner action that
   starts this clock. No compliance claim before it closes.
4. **AEIC platform:** C2 [P, ready] → blind live holdout [L] →
   G0 [O]; RD-012 additionally blocked on py3.13 + sign-off.
   C2 is the highest-value authorized-now node (unblocks router
   use of Day2 corrections + abstention acceptance).

## Ready now within existing authorization (no new budget)
C2 router wiring + abstention test; C3 contracts (switches/
comparator/bandgap); C5 layout planning; C6 PSRR/creep-Q/security
prep; C7 offline done (this package), live holdout proposal;
C8 manifest/queue hygiene; A0 dry-run re-verification prep.
## Blocked on owner (do not start)
A1 F5 adoption, C1 live budget, A4/C4 flicker, A2 freeze/A0,
A3 KLayout install, A5 spec, A6 standards spend, A7 production,
A10 RD-012, A11 G0, A12 resume 3-hourly job (paused).
