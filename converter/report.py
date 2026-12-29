"""Generate a public summary, distinguishing attempts from the last signed snapshot."""
from pathlib import Path
import json,os,shutil
out=Path('out')
site=Path('site')
site.mkdir(exist_ok=True)
def load(p): return json.loads(p.read_text()) if p.is_file() else []
def index(rows): return {(r['repo'],r['path'],r['name']):r for r in rows}
rows=load(out/'catalog.json')
before=index(load(site/'catalog.json'))
latest=index(rows)
passed=(out/'passed').exists()
signed=load(site/'test/catalog.json')
security=load(out/'security-summary.json') or {}
publication=load(site/'release-status.json') or {}
smoke=(out/'smoke-passed').exists() or passed
fields=['version','release','dependencies','license']
delta=[dict(package=list(k),changed=[f for f in fields if before.get(k,{}).get(f)!=r.get(f)]) for k,r in latest.items() if k not in before or any(before[k].get(f)!=r.get(f) for f in fields)]
if rows:
    shutil.copy(out/'catalog.json',site/'catalog.json')
    shutil.copy(out/'discovery.json',site/'discovery.json')
    (site/'changes.json').write_text(json.dumps(dict(changes=delta,removed=list(before.keys()-latest.keys())),indent=2))
if (out/'recommended.json').is_file():
    shutil.copy(out/'recommended.json',site/'recommended.json')
    shutil.copy('appstore/assets/categories.webp',site/'categories.webp')
for f in ('apps.json','assessment.json','observer-tests.json','migration-queue.json','contracts.json','trace-results.json','dependency-inventory.json','vulnerability-report.json','security-summary.json'):
    if (out/f).is_file():shutil.copy(out/f,site/f)
built=sum(r['status']=='built' for r in rows)
partial=sum(r.get('scope')=='upstream-partial' and r['status']=='built' for r in rows)
observers=sum(r.get('scope')=='native-observer' and r['status']=='built' for r in rows)
unique_count=len(set(r['name'] for r in rows))

published=sum(r['status']=='built' for r in signed)
run=os.environ['GITHUB_RUN_ID']
summary=f"""# Axion OS · Compatibility dashboard

[Run {run}](https://github.com/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{run}) · {'ARM64 smoke passed' if smoke else 'Smoke incomplete or failed'} · Runtime CVE gate: {security.get('status','not completed')} · Signed APT: {publication.get('signed_apt','unknown')}

| LuCI source entries | Count |
|---|---:|
| Discovered | {len(rows)} |
| Distinct names | {len(set(r['name'] for r in rows))} |
| Full upstream ports validated | 0 |
| Partial upstream ports | {partial} |
| Native read-only observers | {observers} |
| Distinct names still awaiting full port validation | {unique_count} |
| Built | {built} |
| Passed smoke suite | {built if smoke else 0} |
| Eligible for TEST publication after security | {built if passed else 0} |
| Incompatible or unreviewed, including duplicate sources | {len(rows)-built} |
| Published in signed TEST | {published} |

[Unique application catalogue](apps.json) · [Dependency assessment](assessment.json) · [Runtime dependency inventory](dependency-inventory.json) · [Security summary](security-summary.json) · [Individual ACTF contracts](contracts.json) · [Observer dynamic traces](trace-results.json) · [Full port work queue](migration-queue.json) · [Observer tests](observer-tests.json) · [Board recommendations](recommended.json) · [Category illustrations](categories.webp) · [Catalogue and quarantine reasons](catalog.json) · [Source pins and security-related commit candidates](discovery.json) · [Metadata changes](changes.json)

Counts exclude infrastructure packages. A failed discovery may leave links pointing to the last complete report. No hardware certification.
"""
(site/'README.md').write_text(summary)
print(summary)
