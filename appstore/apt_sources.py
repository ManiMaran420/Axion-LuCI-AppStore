"""Restrict App Store APT transactions to explicitly named Axion trust anchors.

APT verifies repository signatures; we do not accept alternate source URLs,
Trusted=yes, arbitrary key paths or broad distro sources for package operations.
"""
from pathlib import Path
import os,stat

BASE='https://raw.githubusercontent.com/ManiMaran420/Axion-LuCI-AppStore/distribution/'
CHANNELS={
 'offline':('file:/usr/share/axion/prebuilt','test','/etc/apt/keyrings/axion-offline.gpg'),
 'test':(BASE+'test','test','/etc/apt/keyrings/axion-test.gpg'),
 'main':(BASE+'main','main','/etc/apt/keyrings/axion-main.gpg'),
}

def safe_root_file(path):
    try:
        s=path.lstat()
        return stat.S_ISREG(s.st_mode) and s.st_uid==0 and not s.st_mode&0o022 and s.st_size<=131072
    except OSError:return False

def expected(channel):
    uri,suite,key=CHANNELS[channel]
    return {'Types':'deb','URIs':uri,'Suites':suite,'Components':'main','Architectures':'arm64','Signed-By':key}

def parse_deb822(text):
    fields={}
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith('#'):continue
        parts=line.split(':',1)
        if len(parts)!=2 or parts[0] in fields or line.startswith((' ','\t')):raise ValueError('Unsupported Axion source syntax')
        fields[parts[0]]=parts[1].strip()
    return fields

def approved_config(channel,text,kind):
    e=expected(channel)
    if kind=='sources':return parse_deb822(text)==e
    if kind=='list':
        uri,suite,key=CHANNELS[channel]
        lines=[l.strip() for l in text.splitlines() if l.strip() and not l.lstrip().startswith('#')]
        return lines==[f'deb [arch=arm64 signed-by={key}] {uri} {suite} main']
    return False

def curate(dest,source_dir=Path('/etc/apt/sources.list.d'),root=Path('/')):
    """Only copy root-owned exact configurations. The output is world-readable, not writable."""
    dest=Path(dest);dest.chmod(0o755)
    config=[]
    for channel,(_,_,key) in CHANNELS.items():
        for kind in ('sources','list'):
            path=source_dir/f'axion-{channel}.{kind}'
            if not path.exists():continue
            if not safe_root_file(path) or not safe_root_file(root/key.lstrip('/')):
                raise ValueError(f'Unsafe Axion source or signing key: {path.name}')
            if not approved_config(channel,path.read_text(),kind):raise ValueError(f'Unexpected Axion source configuration: {path.name}')
            config.append(channel);break
    for channel in config:
        path=dest/f'axion-{channel}.sources'
        path.write_text(''.join(f'{k}: {v}\n' for k,v in expected(channel).items()))
        path.chmod(0o644)
    return config

def apt_options(source_dir):
    return ['-o','Dir::Etc::sourcelist=/dev/null','-o',f'Dir::Etc::sourceparts={source_dir}',
        '-o','Dir::Cache::pkgcache=','-o','Dir::Cache::srcpkgcache=','-o','Acquire::AllowInsecureRepositories=false',
        '-o','Acquire::AllowDowngradeToInsecureRepositories=false','-o','APT::Get::AllowUnauthenticated=false','-o','APT::Get::AutomaticRemove=false']
