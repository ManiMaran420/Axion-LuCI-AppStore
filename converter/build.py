import hashlib, json, os, re, subprocess, tempfile, csv, sys
from pathlib import Path
from catalogue import recommendations
from assessment import assess, unique
from source_audit import audit, queue
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from actf.contracts import generate

OUT=Path('out')
LIB='usr/lib/axion/'
PREFIX='opt/axion-luci/share/'
profiles=json.loads(Path('adapters/profiles.json').read_text())
mapping=json.loads(Path('manifests/dependencies.json').read_text())
with Path('manifests/native-observers.tsv').open() as stream:
    observers={r['name']:{k:[x for x in r[k].split(',') if x] for k in ('packages','units','probes')} for r in csv.DictReader(stream,delimiter='\t')}
drivers=json.loads(Path('manifests/drivers.json').read_text())
version='0.1.'+os.getenv('GITHUB_RUN_NUMBER','0')+'.'+os.getenv('GITHUB_RUN_ATTEMPT','1')
def digest(b): return hashlib.sha256(b).hexdigest()

def build(name, files, depends, source=None):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        files['usr/share/doc/'+name+'/copyright']=Path('LICENSE').read_text()
        if source:
            files['usr/share/doc/'+name+'/upstream.json']=json.dumps(source,indent=2)
        for key,data in files.items():
            dest=root/key
            dest.parent.mkdir(parents=True,exist_ok=True)
            if isinstance(data,bytes): dest.write_bytes(data)
            else: dest.write_text(data)
            if key.startswith('usr/bin/'): dest.chmod(0o755)
        (root/'DEBIAN').mkdir()
        if source:
            guard=root/'DEBIAN/preinst'
            guard.write_text(Path('security/preinst').read_text())
            guard.chmod(0o755)
        (root/'DEBIAN/control').write_text(f"""Package: {name}
Version: {version}
Architecture: arm64
Section: admin
Priority: optional
Maintainer: Axion OS <61080503+ManiMaran420@users.noreply.github.com>
Depends: {depends}
Description: Axion OS TEST {name} for Armbian
""")
        subprocess.run(['dpkg-deb','--root-owner-group','-Zxz','-z2','--build',tmp,str(OUT/'pool')],check=True)

def convert(row):
    name=row['name']
    if row['drivers']: raise ValueError('Kernel capability and hardware review required')
    if name not in profiles: raise ValueError('No reviewed adapter')
    if row['license']!='Apache-2.0': raise ValueError('License review required')
    view,fn,expected,category,summary=profiles[name]
    root=Path('cache')/row['repo']
    src=root/row['path']
    path=src/('htdocs/luci-static/resources/view/'+view+'.js')
    if not path.resolve().is_relative_to(root.resolve()) or not path.is_file(): raise ValueError('View unavailable')
    js=path.read_text()
    m=re.search('function '+fn+r'\(.*?\n}',js,re.S)
    if not m or digest(m[0].encode())!=expected: raise ValueError('Changed upstream function requires review')
    required={'luci-base','hd-idle','lsblk'} if fn=='disk' else {'luci-base','irqbalance'}
    if set(x.lstrip('+') for x in row['dependencies'].split())!=required: raise ValueError('Dependency drift')
    # Only the audited function enters executable output. Keep originals for attribution.
    package='axion-'+name
    doc='usr/share/doc/'+package+'/'
    row.update(category=category,summary=summary,package=package,adapter=fn,scope='upstream-partial')
    if name=='luci-app-irqbalance':
        row.update(control='irqbalance',summary='Native IRQ monitoring and configuration: service, cache depth, interval, CPU and IRQ exclusions, debug. Requires installed native irqbalance and hardware validation.')
    code='// Apache-2.0 · modified for read-only Axion views. See '+doc+'\n'+m[0]+'\n'
    files={doc+path.name:js,doc+'Makefile':(src/'Makefile').read_text(),LIB+fn+'.js':code}
    build(package,files,'axion-compat'+(', util-linux' if fn=='disk' else ''),row)

def native_observer(row):
    # Original Axion diagnostics; no OpenWrt daemon, scripts, library or kernel binaries.
    profile=observers[row['name']]
    package='axion-'+row['name']+'-observer'
    row.update(package=package,adapter='observer',scope='native-observer',
        summary='Native read-only observation. Original upstream configuration features remain unported.',
        observer_profile=profile)
    build(package,{LIB+'observers/'+package+'.json':json.dumps(profile)},'axion-compat, python3',row)

def category(name):
    for group,pattern in [
        ('Themes','luci-theme-'),('Wireless','wifi|wlan|wireless|wifischedule'),
        ('5G and LTE','modem|qmi|mbim|sms|3g|4g|5g|lte'),('VPN','vpn|wireguard|tailscale|zerotier'),
        ('Firewall','firewall|banip|nft|iptables'),('DNS and DHCP','dns|dhcp|adblock|unbound'),
        ('Monitoring','stat|monitor|collectd|irqbalance|watchcat|nlbw'),
        ('Storage','disk|samba|hd-idle|nfs|mount|usb|ksmbd'),('Multimedia','dlna|music|mpd|mjpg'),
        ('Network','luci-proto-|network|route|babel|olsr|mwan|upnp|qos|sqm|lldp'),
        ('System','system|reboot|upgrade|power|led|attended'),('Services','server|http|ssh|ftp|cron|aria2')]:
        if re.search(pattern,name):return group
    return 'Utilities'

def main():
    (OUT/'pool').mkdir(exist_ok=False)
    rows=[]
    selected=set()
    for feed in json.loads((OUT/'discovery.json').read_text()):
        for row in feed['apps']:
            rows.append(row)
            row['mapping']={k:mapping.get(k) for k in (x.lstrip('+') for x in row['dependencies'].split())}
            row['drivers']={k:drivers.get(k) for k in re.findall(r'kmod-[a-zA-Z0-9+.-]+',row['dependencies'])}
            row['url']='https://github.com/'+row['repo']+'/tree/'+row['commit']+'/'+row['path']
            row.update(status='quarantined',category=category(row['name']))
            if row['name'] in selected:
                row['reason']='Alternative upstream for selected port'
                continue
            try:
                if row['name'] in observers: native_observer(row)
                else: convert(row)
            except (ValueError,OSError,subprocess.CalledProcessError) as e:
                row['reason']=str(e)
                if row['name'] in profiles: print(row['name'],row['repo'],e)
            else:
                selected.add(row['name'])
                row.update(status='built',deb_version=version)
    for row in rows:row['source_audit']=audit(row)
    assessment=assess(rows)
    apps=unique(rows)
    (OUT/'apps.json').write_text(json.dumps(apps,ensure_ascii=False,indent=1))
    contracts=generate(rows,apps)
    contract_json=json.dumps(contracts,ensure_ascii=False,indent=1)
    (OUT/'contracts.json').write_text(contract_json)
    (OUT/'migration-queue.json').write_text(json.dumps(queue(apps),indent=1))
    (OUT/'assessment.json').write_text(json.dumps(assessment))
    catalog=json.dumps(rows,ensure_ascii=False,indent=1)
    (OUT/'catalog.json').write_text(catalog)
    plan=json.dumps(recommendations(rows),ensure_ascii=False,indent=1)
    (OUT/'recommended.json').write_text(plan)
    if not profiles.keys() <= selected: raise SystemExit('Regression gate: missing baseline port')
    build('axion-compat',{LIB+'axion.py':Path('compat/axion.py').read_text(),LIB+'observer.py':Path('compat/observer.py').read_text(),
        LIB+'control.py':Path('compat/control.py').read_text(), 'usr/bin/axion-app-control':'#!/bin/sh\nexec /usr/bin/python3 -I /usr/lib/axion/control.py "$@"\n',
        LIB+'hardware.py':Path('compat/hardware.py').read_text(),LIB+'drivers.json':Path('manifests/drivers.json').read_text(),
        **{'usr/lib/systemd/system/'+p.name:p.read_text() for p in Path('compat').glob('axion-driver-check.*')}},'python3, util-linux')
    build('axion-appstore',{LIB+'catalog.json':catalog,LIB+'apps.json':json.dumps(apps,ensure_ascii=False),LIB+'recommended.json':plan,LIB+'categories.webp':Path('appstore/assets/categories.webp').read_bytes(),LIB+'index.html':Path('appstore/index.html').read_text(),
        'usr/bin/axion-appstore':Path('appstore/server.py').read_text(),LIB+'apt_sources.py':Path('appstore/apt_sources.py').read_text(),
        PREFIX+'luci/menu.d/axion-store.json':Path('appstore/menu.json').read_text(),
        PREFIX+'ucode/luci/template/axion-store.ut':Path('appstore/view.ut').read_text()},'axion-compat, apt, dpkg')
    build('axion-actf',{LIB+'actf/contracts.json':contract_json,
        LIB+'actf/kernel-capabilities.json':Path('manifests/kernel-capabilities.json').read_text(),
        LIB+'actf/preflight.py':Path('actf/preflight.py').read_text(),
        'usr/bin/axion-test-data':Path('actf/axion-test-data').read_text(),
        **{'usr/lib/systemd/system/'+p.name:p.read_text() for p in Path('actf').glob('axion-test-data.*')}},'python3, kmod, axion-compat, axion-appstore')
    debs=sorted((OUT/'pool').glob('*.deb'))
    components=[dict(type='application',name=p.name.split('_')[0],version=version,
        hashes=[{'alg':'SHA-256','content':digest(p.read_bytes())}],
        licenses=[{'license':{'id':'Apache-2.0'}}]) for p in debs]
    (OUT/'sbom.json').write_text(json.dumps(dict(bomFormat='CycloneDX',specVersion='1.5',version=1,components=components)))
    (OUT/'provenance.json').write_text(json.dumps(dict(commit=os.getenv('GITHUB_SHA'),run=os.getenv('GITHUB_RUN_ID'),
        inputs=[(r['url'],r['adapter']) for r in rows if r['status']=='built'],outputs=components)))
if __name__=='__main__': main()
