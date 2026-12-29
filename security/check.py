import subprocess,tarfile,io,json
from pathlib import Path
for deb in Path('out/pool').glob('*.deb'):
    assert subprocess.check_output(['dpkg-deb','-f',deb,'Architecture']).strip()==b'arm64'
    for mode in ('--ctrl-tarfile','--fsys-tarfile'):
        with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['dpkg-deb',mode,deb]))) as archive:
            for m in archive:
                if m.isdir(): continue
                assert m.isfile() and not m.mode&0o6022 and '..' not in m.name.split('/')
                if mode=='--ctrl-tarfile':
                    if m.name=='./preinst':
                        assert archive.extractfile(m).read()==Path('security/preinst').read_bytes()
                        continue
                    assert m.name=='./control'
                else: assert m.name in ('./usr/lib/systemd/system/axion-driver-check.service','./usr/lib/systemd/system/axion-driver-check.path','./usr/lib/systemd/system/axion-test-data.service','./usr/lib/systemd/system/axion-test-data.timer','./usr/bin/axion-test-data') or m.name.startswith(('./usr/lib/axion/','./usr/share/doc/','./opt/axion-luci/share/','./usr/bin/axion-appstore'))
                data=archive.extractfile(m).read()
                assert not data.startswith(b'\x7fELF') and b'BEGIN PRIVATE KEY' not in data
for row in json.load(open('out/catalog.json')):
    if row['status']=='built' and row.get('scope')=='upstream-partial': assert row['license']=='Apache-2.0'
    if row.get('scope')=='native-observer':
        assert row['package'].endswith('-observer') and row['adapter']=='observer'
