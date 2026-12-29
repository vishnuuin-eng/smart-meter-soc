import sys; sys.path.insert(0,'src')
from agents import *
def test_role(): assert DeviceRole('M1','input',15,2,50,.15).gm_uS==750
def test_reason(): assert ReasoningAnswer('a','b','c','d','e','f').score_proxy()==100
def test_layout(): assert not all(layout_ready(['DRC']).values())
