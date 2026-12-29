"""Fail closed on unexpected package paths, ownership, hooks or executable binaries."""
import subprocess,tarfile,io,json,re
from pathlib import Path

PACKAGE=re.compile(r'axion-luci-(?:app|proto|theme)-[a-z0-9+.-]+-observer')
STATIC={
 'axion-compat':{'usr/lib/axion/axion.py','usr/lib/axion/control.py','usr/bin/axion-app-control','usr/lib/axion/observer.py','usr/lib/axion/hardware.py','usr/lib/axion/drivers.json','usr/lib/systemd/system/axion-driver-check.path','usr/lib/systemd/system/axion-driver-check.service'},
 'axion-appstore':{'usr/lib/axion/catalog.json','usr/lib/axion/apps.json','usr/lib/axion/recommended.json','usr/lib/axion/categories.webp','usr/lib/axion/index.html','usr/lib/axion/apt_sources.py','usr/bin/axion-appstore','opt/axion-luci/share/luci/menu.d/axion-store.json','opt/axion-luci/share/ucode/luci/template/axion-store.ut'},
 'axion-actf':{'usr/lib/axion/actf/contracts.json','usr/lib/axion/actf/kernel-capabilities.json','usr/lib/axion/actf/preflight.py','usr/bin/axion-test-data','usr/lib/systemd/system/axion-test-data.service','usr/lib/systemd/system/axion-test-data.timer'},
 'axion-luci-app-irqbalance':{'usr/lib/axion/parseInterrupts.js','usr/share/doc/axion-luci-app-irqbalance/Makefile','usr/share/doc/axion-luci-app-irqbalance/irqbalance.js'},
 'axion-luci-app-hd-idle':{'usr/lib/axion/disk.js','usr/share/doc/axion-luci-app-hd-idle/Makefile','usr/share/doc/axion-luci-app-hd-idle/hd_idle.js'},
}

def paths(package):
    own=f'usr/share/doc/{package}/'
    common={own+'copyright'}
    if package in STATIC:
        return common|STATIC[package]|({own+'upstream.json'} if package.startswith('axion-luci-') else set())
    if PACKAGE.fullmatch(package):return common|{own+'upstream.json',f'usr/lib/axion/observers/{package}.json'}
    raise ValueError('Unapproved package '+package)

def member_name(member):
    name=member.name
    if name.startswith('./'):name=name[2:]
    if name in ('','.','./') and member.isdir():return ''
    if name.startswith('/') or any(p in ('','..','.') for p in name.split('/')):raise ValueError('Unsafe archive path '+member.name)
    if member.uid!=0 or member.gid!=0 or member.mode&0o6022:raise ValueError('Unsafe archive ownership or mode '+member.name)
    if not (member.isfile() or member.isdir()):raise ValueError('Non-regular archive object '+member.name)
    return name

def verify(deb):
    package=subprocess.check_output(['dpkg-deb','-f',deb,'Package'],text=True).strip()
    assert subprocess.check_output(['dpkg-deb','-f',deb,'Architecture']).strip()==b'arm64'
    allowed=paths(package)
    for mode in ('--ctrl-tarfile','--fsys-tarfile'):
        expected={'control'}|({'preinst'} if package.startswith('axion-luci-') else set()) if mode=='--ctrl-tarfile' else allowed
        files=set();seen=set()
        with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['dpkg-deb',mode,deb]))) as archive:
            for m in archive:
                name=member_name(m)
                if name in seen:raise ValueError('Duplicate archive path '+name)
                seen.add(name)
                if m.isdir():
                    if name and not any(p.startswith(name+'/') for p in expected):raise ValueError('Unexpected archive directory '+name)
                    continue
                if name not in expected:raise ValueError('Unexpected archive file '+name)
                files.add(name);data=archive.extractfile(m).read()
                if mode=='--ctrl-tarfile' and name=='preinst':assert data==Path('security/preinst').read_bytes()
                else:assert not data.startswith(b'\x7fELF') and b'BEGIN PRIVATE KEY' not in data
        if files!=expected:raise ValueError(f'Incomplete {package} package payload: {expected-files}')
    return package

def main():
    packages=[verify(p) for p in Path('out/pool').glob('*.deb')]
    assert packages and len(packages)==len(set(packages))
    for row in json.load(open('out/catalog.json')):
        if row['status']=='built' and row.get('scope')=='upstream-partial':assert row['license']=='Apache-2.0'
        if row.get('scope')=='native-observer':assert row['package'].endswith('-observer') and row['adapter']=='observer'
    print('Exact file policy verified:',len(packages),'DEBs')
if __name__=='__main__':main()
