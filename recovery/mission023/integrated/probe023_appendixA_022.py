from pathlib import Path
from tempfile import TemporaryDirectory
import sys, json, subprocess
sys.path.insert(0, 'mission022/integrated')
import runner022 as R
assert __debug__ and not R.preflight_decks()
rid='check022'
sha=R.build_manifest(rid)[1]
clear=R.make_permission(rid,sha)
stop=R.make_permission(rid,sha,disposition='blocked')
for case in ['active','pin','control']:
    with TemporaryDirectory() as tmp:
        root=Path(tmp)/'run'
        fake=R.CountingFakeSimulator022()
        def enter(perm, **kw):
            return R.run022(root,run_id=rid,permission=perm,simulator=fake,**kw)
        def cut(point,name):
            if name!=R.DECKS[0]['name'] or point!='after_commit': return
            assert fake.calls==1
            if case!='active': raise R.SimulatedCut()
            deny=Path(tmp)/'stop.json'
            deny.write_text(json.dumps(stop))
            r=subprocess.run([sys.executable,'-B',R.__file__,'--root',str(root),'--run-id',rid,'--permission-file',str(deny)],capture_output=True,text=True,timeout=30)
            print(case,'concurrent stop',r.returncode,json.loads(r.stdout)['status'])
        try:
            result=enter(clear,cut_hook=cut)
        except R.SimulatedCut:
            kw={'deck_dir':Path(tmp)/'missing'} if case=='pin' else {}
            print(case,'between entries stop',enter(stop,**kw)['status'])
            result=enter(clear,resume=True)
        print(case,result['status'],'extra calls after stop request',fake.calls-1)
        receipt=json.loads(R._artifact_paths(root,R.DECKS[0])[3].read_text())
        print('receipt measurement keys',sorted(receipt['measurement_result']))
