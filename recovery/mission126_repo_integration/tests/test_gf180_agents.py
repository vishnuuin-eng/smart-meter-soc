import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__),'..','src'))
from gf180_agents import Lookup, size_role, finger_plan
def test_lookup_inverse():
    r=Lookup().lookup(gm_id=15,L=2.0,Vds=1.0,ID=48e-6)
    assert r['status']=='ok' and r['values']['w_um_for_id_target']>0
def test_abstain_out_of_range():
    assert Lookup().lookup(gm_id=15,L=20,Vds=1.0)['status']=='abstain'
    assert size_role('input',1e-3,2,2,1.0)['status']=='abstain'  # role fence
def test_size_multicorner():
    r=size_role('input',382e-6,12,2.0,1.0)
    assert r['status']=='ok' and r['W_um_design']>=r['typical']['W_um']
    print(r)
def test_fingers():
    f=finger_plan(225); assert f['finger_um']<=10 and f['m']>=23
if __name__=='__main__':
    for n,f in list(globals().items()):
        if n.startswith('test_'): f(); print(n,'PASS')
