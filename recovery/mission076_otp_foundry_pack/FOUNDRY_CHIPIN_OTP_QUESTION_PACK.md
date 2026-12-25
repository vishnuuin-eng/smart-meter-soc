# Mission 076 — Foundry / ChipIN OTP question pack (SEND-READY, NOT SENT)

Status: prepared 2026-12-25. **Not sent.** No recipient, sender
identity, confidentiality/NDA status, volume, or deadline has been
supplied or approved. Owner must fill every `OWNER_FILL` field and
explicitly approve sending. Production HOLD; eFuse OTP + ROM
verifier is an unfrozen working baseline.

## Why this is urgent

A "no" on qualified OTP, boot-time read at our supply, or in-field
programming changes the security architecture, not just a macro
choice. In-field programming carries **both** key revocation and
the anti-rollback counter. Factory-only fusing could still hold
public-key hashes, but would lose both field functions and require
another answer for them (see
`OTP_ARCHITECTURE_CONTINGENCY.md`).

The 5 V question also affects **every boot**, not only field
programming: the open-PDK eFuse Liberty corners are 4.5/5.0/5.5 V,
so boot-time reads are not characterised at our 3.3 V core supply.
If reads need a 5 V rail, the ROM verifier depends on that rail and
on level shifters at every boot, including supply sequencing and
brownout behaviour. That is a freeze gate.

## Owner fills before sending

- `OWNER_FILL`: sender name / organisation / role
- `OWNER_FILL`: recipient (foundry / ChipIN contact + channel)
- `OWNER_FILL`: confidentiality / NDA status of this enquiry
- `OWNER_FILL`: target process option / PDK revision / metal stack
  (working assumption in our design: GF180MCU, 3.3 V core,
  -40 to +105 C operating target — confirm exact option)
- `OWNER_FILL`: expected volume / MPW vs production route
- `OWNER_FILL`: answer deadline and decision it gates
- `OWNER_FILL`: whether company registration / ChipIN access is in
  place or in progress

Do not send with any `OWNER_FILL` remaining. Do not attach private
design material beyond the context below without separate approval.

---

## Draft message (copy-ready once fills are complete)

Subject: Qualified OTP/eFuse macro for GF180MCU smart-meter SoC —
boot read at 3.3 V core, in-field programming, revocation and
anti-rollback

Hello `OWNER_FILL`,

We are designing a single-phase smart-meter SoC on GF180MCU
(3.3 V core, -40 to +105 C target). Our working security baseline
is a ROM boot verifier anchored in one-time-programmable storage:
we would fuse only public-key hashes (at least two slots, for key
revocation), plus revocation bits and a small monotonic
anti-rollback counter that is bumped only for security fixes,
after the new image has booted successfully. No signing private
key and no device secret would be stored in fuses.

In the open PDK we find eFuse macros
(`gf180mcu_re_efuse`, e.g. Wishbone 32x8 / 128x8 / 64x32) whose
Liberty corners are 4.5/5.0/5.5 V. We have not found a qualified
production OTP datasheet, programming specification, retention /
read-margin / failure-rate data, or in-field programming
qualification. Before we freeze this architecture we need the
following, for our exact process option
(`OWNER_FILL`: option / PDK revision / metal stack):

1. Is there a **qualified OTP/eFuse macro or IP** for our process
   option, qualified over -40 to +105 C? Which macro sizes, and
   what area, licensing, and MPW-vs-production availability?
2. **Boot-time read:** what supply voltage(s) do reads require with
   a 3.3 V core? Are reads characterised at 3.3 V, or is a 5 V
   rail required at every boot? What level shifting is required
   between the macro and 3.3 V logic, and are qualified level
   shifters / isolation cells available?
3. **Sequencing and brownout:** what supply sequencing, ramp,
   reset, and brownout conditions must hold for a valid boot read?
   What does the macro output during ramp, brownout, or a missing
   5 V rail — can it output a false "valid" pattern, and what
   power-good / interlock design do you recommend so boot fails
   closed?
4. **In-field programming:** is programming after packaging, in
   the field, qualified? At what voltage, current, pulse width,
   pulse count, and temperature range? What on-chip generation
   (charge pump) or external supply is expected, and what are the
   limits on simultaneous bits, total burns, and interrupted /
   power-loss-interrupted burns?
5. **Factory programming:** if in-field programming is not
   qualified, what factory / wafer-sort / package-test programming
   flow is qualified, at what voltage and current, and can
   individual units receive different fuse contents (per-unit
   provisioning)?
6. **Reliability data:** retention (years, temperature), read
   margin over PVT and ageing, read-disturb limits, programmed /
   unprogrammed resistance distributions, sense-amplifier margin,
   ECC or redundancy recommendations, and failure-rate / FIT data
   for both failure-to-program and false-read.
7. **5 V generation:** can a 5 V supply or charge pump be added on
   our process option? What qualified IP exists, and at what area,
   current capability, efficiency, noise, and cost? Is an external
   5 V pin/package option preferred?
8. **Security / test:** are fuse contents readable through test,
   scan, or debug paths after provisioning, and what lock /
   disable mechanisms exist? (Our fused values are public-key
   hashes, but revocation/rollback state must not be alterable.)
9. **Design rules / signoff:** which DRC/LVS/PEX decks, models
   (timing, power, programming), and application notes cover the
   qualified macro, and are there keep-out, guard-ring, or
   high-current routing requirements for programming?
10. If no qualified OTP exists for our option: what do you
    recommend instead — another process option, licensed OTP IP,
    or an external secure element — and what would each imply for
    area, cost, schedule, and ChipIN/MPW access?

A negative answer on (2) or (4) changes our architecture
(revocation and anti-rollback would need another mechanism), so
even a preliminary answer by `OWNER_FILL` (deadline) would help
us avoid freezing the wrong design.

Thank you,
`OWNER_FILL` (name / organisation / contact)

---

## Technical annex (attach or paste if recipient wants detail)

- Core supply 3.3 V; no 5 V rail in current floorplan. Die
  3.3 x 3.3 mm working target; AFE keepout and SRAM already
  budgeted, so OTP + any 5 V generation must be area-priced.
- Fuse contents (working estimate, exact map TBD): two 256-bit
  public-key hash slots, revocation bits, unary anti-rollback
  counter (security fixes only), redundancy/ECC as recommended.
  1024-bit-class macro likely sufficient if qualified.
- Read pattern: full read at every boot by ROM verifier before
  executing external-flash firmware; occasional read-back verify
  after a field burn. No high-frequency reads.
- Write pattern: factory provisioning; field burns only for key
  revocation and security-fix rollback bumps — rare, but must be
  power-loss safe (interrupted burn must neither brick the meter
  nor leave rollback/revocation open).
- Temperature target -40 to +105 C for all gates; 125 C is margin
  evidence only.
- Open-PDK evidence motivating the questions: `gf180mcu_re_efuse`
  macros present with GDS/LEF/lib/Verilog; Liberty nom_voltage
  4.50/5.00/5.50 V; macro sizes e.g. wb 32x8 222.73x365.825 um,
  wb 128x8 464.46x365.825 um, wb 64x32 206.13x1311.065 um.
  Design rules for eFuse/OTP devices exist; that is not macro
  qualification. No programming V/I/pulse, retention, read-margin,
  or failure-rate specification found in the open PDK.
- Explicitly not asked / not disclosed: signing keys, device
  secrets, DLMS key design (separate decision), customer/tender
  identity.

## Answer handling

Record answers verbatim with source/date in the contingency file,
then re-run the freeze gate. Silence is not approval: fallback is
the factory-only / secure-element contingency, not assuming
in-field programming works.
