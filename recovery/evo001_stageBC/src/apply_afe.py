"""Apply corrected adapter to reported Mission093-097 AFE evidence.
Registered manifest requires layout+PEX artifacts; schematic-only
submissions => NOT_QUALIFIED. No silent promotion."""
import json, sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from evidence_adapter import (Gate, Record, AcceptanceManifest,
                              register_manifest, verify, sha256_bytes)
PROV = {"pdk":"gf180mcu","deck":"mission093-097","model":"open",
        "simulator":"ngspice42","seed":"reported"}
ARTS = {"schematic": b"s", "raw": b"r"}
FULL = tuple((k, sha256_bytes(v)) for k, v in
             {"schematic":b"s","raw":b"r","layout":b"l","pex":b"p"}.items())
def rec(cid, meas, gates):
    man = AcceptanceManifest(cid+"-manifest", tuple(gates), FULL, "topo-afe",
                             tuple(sorted(PROV.items())))
    register_manifest(man)
    return Record(cid, dict(ARTS), meas, man, topology_hash="topo-afe",
                  provenance=dict(PROV))
cases = {
 "PGA096": rec("pga096",
   {"gain_err_pct":{"nom":(0.805,"%")},"asym_pct":{"nom":(0.242,"%")}},
   [Gate("gain_err_pct","%",hi=2.0), Gate("asym_pct","%",hi=0.5)]),
 "LDO097": rec("ldo097",
   {"psrr_db":{"nom":(26.35,"dB")},"brownout_ma":{"nom":(-34.9,"mA")}},
   [Gate("psrr_db","dB",lo=25), Gate("brownout_ma","mA",lo=-5)]),
 "BG093": rec("bg093",
   {"nb_overshoot_mv":{"nom":(34.7,"mV")}},
   [Gate("nb_overshoot_mv","mV",hi=50), Gate("trim_mc_pass","bool",lo=1)]),
}
if __name__ == "__main__":
    print(json.dumps({k: verify(v) for k, v in cases.items()}, indent=1))
