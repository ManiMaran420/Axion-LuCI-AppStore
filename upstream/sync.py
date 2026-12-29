import concurrent.futures, json, os, re, subprocess
from pathlib import Path

def git(root,*args):
    return subprocess.check_output(['git','-C',root,*args],text=True).strip()

def sync(repo):
    root=Path('cache')/repo
    url='https://github.com/'+repo
    if not root.exists():
        root.parent.mkdir(parents=True,exist_ok=True)
        subprocess.run(['git','clone','-q','--filter=blob:none',url,root],check=True)
    else:
        git(root,'fetch','origin')
        git(root,'checkout','--detach','origin/HEAD')
    head=git(root,'rev-parse','HEAD')
    alerts=git(root,'log','--since=7 days ago','-i','--extended-regexp','--grep=CVE-|security|vulnerab','--format=%H %s')
    rows=[]
    for p in sorted(root.rglob('Makefile')):
        if p.is_symlink() or not p.resolve().is_relative_to(root.resolve()): continue
        name=p.parent.name
        data=p.read_text(errors='replace').replace('\\\n',' ')
        def field(key):
            m=re.search(r'^\s*'+key+r'\s*:?=[ \t]*(.*)$',data,re.M)
            return m[1].strip() if m else ''
        names=set(re.findall(r'^define Package/(luci-(?:app|theme|proto)-[a-z0-9+.-]+)\s*$',data,re.M))
        if re.fullmatch('luci-(app|theme|proto)-[a-z0-9+.-]+',name): names.add(name)
        for n in sorted(names):
            rows.append(dict(name=n,repo=repo,path=str(p.parent.relative_to(root)),commit=head,
                title=field('LUCI_TITLE') or field('TITLE') or n,license=field('PKG_LICENSE'),
                version=field('PKG_VERSION') or field('PKG_SOURCE_VERSION'),release=field('PKG_RELEASE'),
                dependencies=field('LUCI_DEPENDS') or field('DEPENDS')))
    print(repo,head,len(rows),flush=True)
    return dict(repo=repo,commit=head,security_candidates=alerts.splitlines(),apps=rows)

if __name__=='__main__':
    Path('out').mkdir(exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        feeds=list(pool.map(sync,[org+'/'+feed for org in ('openwrt','immortalwrt') for feed in ('luci','packages','routing')]))
    Path('out/discovery.json').write_text(json.dumps(feeds,indent=2))
