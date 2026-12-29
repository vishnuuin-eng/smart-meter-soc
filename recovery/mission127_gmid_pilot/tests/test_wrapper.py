import os,sys
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..','src'))
from wrapper import size_crosscheck
def test_ok():
    r=size_crosscheck(); assert r['status']=='ok' and 200<r['W_pygmid_um']<230, r; print(r)
def test_fences():
    assert size_crosscheck(gm_id=26)['status']=='abstain'
    assert size_crosscheck(L=20)['status']=='abstain'
    assert size_crosscheck(Vds=10)['status']=='abstain'
    assert size_crosscheck(corner='fs')['status']=='abstain'
if __name__=='__main__':
    test_ok(); print('test_ok PASS'); test_fences(); print('test_fences PASS')
