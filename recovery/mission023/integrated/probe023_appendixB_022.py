from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from types import SimpleNamespace
sys.path.insert(0,'mission022/integrated')
import runner022 as R
reader,ext=R.load_measurement_modules()
spec=R.DECKS[0]
def changed(trace,**kw):
    m=ext.extract_from_raw_trace(trace,**kw)
    assert m['status']=='OK' and len(m['samples_V'])==12
    m['samples_V'][0]+=0.001
    return m
with TemporaryDirectory() as tmp:
    for k in ['perturbed','deck_title']:
        R._EVAL_CACHE.clear()
        raw=Path(tmp)/(k+'.raw')
        title=(R.DECK_DIR/(spec['name']+'.spice')).read_text().splitlines()[0] if k=='deck_title' else None
        raw.write_text(R.make_synthetic_raw(spec,-572.86,title=title))
        extractor=ext if title else SimpleNamespace(extract_from_raw_trace=changed)
        m=R.evaluate_raw(reader,extractor,spec,raw)
        print(k,m['status'],m['errors'],R.verdicts_for(spec,m)[:2])
