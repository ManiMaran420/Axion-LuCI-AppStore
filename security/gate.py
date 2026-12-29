"""Require a successful Ubuntu OS scan; block any reported high or critical runtime CVE."""
import json,sys
from collections import Counter
from pathlib import Path

def assess(report,inventory):
    os_info=(report.get('Metadata') or {}).get('OS') or {}
    if os_info.get('Family','').lower()!='ubuntu' or not str(os_info.get('Name','')).startswith('24.04'):
        raise ValueError('Trivy did not identify Ubuntu Noble')
    results=[x for x in report.get('Results') or [] if x.get('Class')=='os-pkgs' and x.get('Type')=='ubuntu']
    if not results:raise ValueError('OS package scanner returned no Ubuntu result')
    scanned={p.get('Name') for x in results for p in x.get('Packages') or []}
    expected={p['name'] for p in inventory['packages'] if not p['name'].startswith('axion-')}
    if not expected or not expected<=scanned:raise ValueError('Incomplete Ubuntu package inventory: '+', '.join(sorted(expected-scanned)))
    findings=[v for x in results for v in x.get('Vulnerabilities') or [] if v.get('PkgName') in expected]
    counts=Counter(v.get('Severity','UNKNOWN').upper() for v in findings)
    blocked=[{'package':v.get('PkgName'),'id':v.get('VulnerabilityID'),'installed':v.get('InstalledVersion'),'fixed':v.get('FixedVersion')} for v in findings if v.get('Severity','').upper() in ('HIGH','CRITICAL')]
    return {'status':'blocked' if blocked else 'passed','scanner':'Trivy (pinned binary), Ubuntu vendor vulnerability database','scope':inventory['scope'],'ubuntu_packages':len(expected),'counts':dict(sorted(counts.items())),'high_or_critical':blocked,'limitations':'No guarantee of absence of vulnerabilities. Original Axion source, optional services, target kernel and physical firmware are outside vendor package CVE coverage.'}

def main():
    dest=Path('out/security-summary.json')
    try:
        report=json.loads(Path('out/vulnerability-report.json').read_text())
        inventory=json.loads(Path('out/dependency-inventory.json').read_text())
        result=assess(report,inventory)
    except (OSError,ValueError,TypeError,KeyError) as exc:
        result={'status':'scan-error','reason':str(exc)}
    dest.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2));sys.exit(0 if result['status']=='passed' else 1)
if __name__=='__main__':main()
