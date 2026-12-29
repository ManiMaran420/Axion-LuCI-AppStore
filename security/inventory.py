"""Conservative installed Depends/Pre-Depends closure for the tested Axion DEBs.

This records installed alternatives and virtual providers, including cross-arch
matches; it can overinclude packages and is not an APT version resolver.
"""
import argparse,json,re
from collections import defaultdict,deque
from pathlib import Path

NAME=re.compile(r'^\s*([a-z0-9][a-z0-9+.-]*)(?::[a-z0-9-]+)?(?:\s|$|\()')
def fields(paragraph):
    row={};key=None
    for line in paragraph.splitlines():
        if line.startswith((' ','\t')) and key:
            row[key]+=' '+line.strip()
        elif ':' in line:
            key,value=line.split(':',1);row[key]=value.strip()
    return row

def names(expr):
    return [match[1] for atom in re.split(r'\||,',expr) if (match:=NAME.match(atom))]

def closure(status, roots):
    records={}; providers=defaultdict(set)
    for paragraph in re.split(r'\n\s*\n', status.strip()):
        row=fields(paragraph)
        if row.get('Status','').split()[1:]!=['ok','installed']:continue
        name=row['Package'];key=(name,row['Architecture'])
        if key in records:raise ValueError(f'Duplicate installed package {key}')
        records[key]=(row,paragraph)
        providers[name].add(key)
        for provide in names(row.get('Provides','')):providers[provide].add(key)
    pending=deque();missing=[];selected=set()
    for root in sorted(set(roots)):
        if root not in providers:raise ValueError('Expected package not installed: '+root)
        pending.extend(sorted(providers[root]))
    while pending:
        key=pending.popleft()
        if key in selected:continue
        selected.add(key);row,_=records[key]
        for field in ('Pre-Depends','Depends'):
            for group in row.get(field,'').split(','):
                if not group.strip():continue
                candidates=set().union(*(providers[n] for n in names(group)))
                if not candidates:missing.append({'package':key[0],'dependency':group.strip()})
                pending.extend(sorted(candidates-selected))
    if missing:raise ValueError('Unresolved installed dependency groups: '+json.dumps(missing))
    rows=[records[key] for key in sorted(selected)]
    inventory=[{'name':r['Package'],'version':r['Version'],'architecture':r['Architecture'],'source':r.get('Source',r['Package'])} for r,_ in rows]
    return '\n\n'.join(p for _,p in rows)+'\n\n',inventory

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rootfs',type=Path);parser.add_argument('report',type=Path);parser.add_argument('packages',nargs='+')
    args=parser.parse_args()
    status,inventory=closure(Path('/var/lib/dpkg/status').read_text(),args.packages)
    for name in ('etc','var/lib/dpkg'):(args.rootfs/name).mkdir(parents=True,exist_ok=True)
    (args.rootfs/'etc/os-release').write_text(Path('/etc/os-release').read_text())
    (args.rootfs/'var/lib/dpkg/status').write_text(status)
    args.report.write_text(json.dumps({'scope':'installed Depends/Pre-Depends closure of tested Axion packages; optional observed services excluded','roots':sorted(set(args.packages)),'packages':inventory},indent=2)+'\n')
    print('Installed dependency packages inventoried:',len(inventory))
if __name__=='__main__':main()
