import json,sys,subprocess
from pathlib import Path
sys.path.insert(0,'/usr/lib/axion')
from observer import observe
root=Path('/usr/lib/axion/observers')
paths=list(root.glob('*.json'))
assert len(paths)>=70
results={}
for path in sorted(paths):
    profile=json.loads(path.read_text())
    res=observe(profile)
    assert set(res['observations'])==set(profile['probes'])
    assert set(res['services'])==set(profile['units'])
    assert set(res['packages'])==set(profile['packages'])
    results[path.stem]={'scope':res['scope'],'probe_count':len(res['observations']),'service_count':len(res['services']),'readable_probe_count':sum(x is not None for x in res['observations'].values())}
Path('out/observer-tests.json').write_text(json.dumps(results,indent=2))
print('Installed observer profiles exercised:',len(results))
# The API accepts only fixed package manifest names; the profile interpreter rejects commands as probe keys.
try: observe({'packages':[],'units':[],'probes':['/bin/sh']})
except ValueError:pass
else:raise AssertionError('unapproved probe accepted')
