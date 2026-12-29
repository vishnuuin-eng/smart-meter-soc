"""Agent contracts: gm/ID sizing, layout, Razavi-style reasoning. No benchmark answers."""
from dataclasses import dataclass, field
import math
@dataclass
class DeviceRole:
    name:str; role:str; gmid:float; L_um:float; ID_uA:float; Vdsat_V:float
    def validate(self):
        assert all(math.isfinite(x) for x in [self.gmid,self.L_um,self.ID_uA,self.Vdsat_V])
        assert 3<=self.gmid<=30 and self.L_um>0 and self.ID_uA>0
        return True
    @property
    def gm_uS(self): return self.gmid*self.ID_uA
@dataclass
class ReasoningAnswer:
    topology:str; device_roles:str; mechanism:str; trend:str; assumptions:str; falsifier:str
    def score_proxy(self):
        # completeness proxy only, NOT Razavi-Bench score
        parts=[self.topology,self.device_roles,self.mechanism,self.trend,self.assumptions,self.falsifier]
        return sum(bool(p.strip()) for p in parts)/len(parts)*100
LAYOUT_GATES=["sizing_table","unit_fingers","common_centroid","dummies","guard","density","signal_flow","DRC","LVS","PEX","postlayout_PVT_MC"]
def layout_ready(done): return {g:(g in done) for g in LAYOUT_GATES}
