"""Allowlisted native application controls. No shell, arbitrary unit or path API."""
import argparse, fcntl, json, os, re, stat, subprocess, tempfile, time
from pathlib import Path

PACKAGE='axion-luci-app-irqbalance'
UNIT='irqbalance.service'
FIELDS={'enabled','deepestcache','interval','banned_cpulist','banirq','debug'}
MARK='# Axion IRQbalance managed configuration v1\n'


def validate(settings, cpus, irqs):
    if not isinstance(settings,dict) or settings.keys()!=FIELDS: raise ValueError('Exact settings required')
    for key in ('enabled','debug'):
        if type(settings[key]) is not bool: raise ValueError(key+' must be boolean')
    for key,lo,hi in [('deepestcache',1,8),('interval',1,3600)]:
        if type(settings[key]) is not int or not lo<=settings[key]<=hi: raise ValueError('Invalid '+key)
    for key,known in [('banned_cpulist',cpus),('banirq',irqs)]:
        values=settings[key]
        if not isinstance(values,list) or len(values)>128 or any(type(v) is not int or v not in known for v in values) or len(set(values))!=len(values):raise ValueError('Invalid '+key)
    if not cpus or set(settings['banned_cpulist'])==set(cpus):raise ValueError('At least one online CPU must remain eligible')
    return {**settings,'banned_cpulist':sorted(settings['banned_cpulist']),'banirq':sorted(settings['banirq'])}


def render(s):
    args=['/usr/sbin/irqbalance','--foreground','--deepestcache='+str(s['deepestcache']),'--interval='+str(s['interval'])]
    if s['debug']:args.append('--debug')
    args.extend('--banirq='+str(v) for v in s['banirq'])
    # Native unit sandbox preserved, only this service's settings overridden.
    unset=['IRQBALANCE_ONESHOT','IRQBALANCE_DEBUG','IRQBALANCE_BANNED_CPUS','IRQBALANCE_ARGS']
    lines=[MARK.rstrip(), '# settings: '+json.dumps(s,sort_keys=True,separators=(',',':')),'[Service]','ExecStart=','ExecStart='+' '.join(args)]
    if s['banned_cpulist']:lines.append('Environment=IRQBALANCE_BANNED_CPULIST='+','.join(map(str,s['banned_cpulist'])))
    else:unset.append('IRQBALANCE_BANNED_CPULIST')
    lines.append('UnsetEnvironment='+' '.join(unset))
    return '\n'.join(lines)+'\n'


def parse(data):
    if data is None:return None
    if not data.startswith(MARK):raise ValueError('Unowned configuration; review manually')
    settings=json.loads(data.splitlines()[1].removeprefix('# settings: '))
    if render(settings)!=data:raise ValueError('Managed configuration changed externally')
    return settings


def interrupt_sample():
    # Bounded native counters, no device names or arbitrary paths from the client.
    try:
        with Path('/proc/interrupts').open() as f:lines=f.read(65536).splitlines()
        cpus=re.findall(r'CPU\d+',lines[0]);totals=[0]*len(cpus)
        for line in lines[1:]:
            if not re.match(r'^\s*\d+:',line):continue
            values=line.split(':',1)[1].split()[:len(cpus)]
            if len(values)==len(cpus) and all(v.isdigit() for v in values):
                totals=[a+int(b) for a,b in zip(totals,values)]
        return dict(zip(cpus,totals))
    except (OSError,IndexError):return {}


def cmd(*args,check=True):
    p=subprocess.run(args,check=check,capture_output=True,text=True,timeout=25,env={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','LC_ALL':'C'})
    return p.stdout.strip()


def safe_dir(path,private=False):
    path.mkdir(parents=True,exist_ok=True,mode=0o700 if private else 0o755)
    st=path.lstat()
    if not stat.S_ISDIR(st.st_mode) or st.st_uid!=0 or st.st_mode & (0o077 if private else 0o022):raise ValueError('Untrusted control directory')


def read_owned(path):
    try:st=path.lstat()
    except FileNotFoundError:return None
    if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o022 or st.st_size>65536:raise ValueError('Untrusted control file')
    return path.read_text()


def atomic(path,data,mode=0o600):
    if data is None:path.unlink(missing_ok=True);return
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False,mode='w') as f:
        tmp=Path(f.name)
        try:
            os.fchmod(f.fileno(),mode);f.write(data);f.flush();os.fsync(f.fileno())
            os.replace(tmp,path)
        finally:tmp.unlink(missing_ok=True)
    fd=os.open(path.parent,os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)


class NativeIRQ:
    drop=Path('/etc/systemd/system/irqbalance.service.d/90-axion.conf')
    state=Path('/var/lib/axion-control')
    def facts(self):
        cpus=set()
        for part in Path('/sys/devices/system/cpu/online').read_text().strip().split(','):
            a,*b=map(int,part.split('-'));cpus.update(range(a,(b[0] if b else a)+1))
        irqs={int(p.name) for p in Path('/proc/irq').iterdir() if p.name.isdigit()}
        return sorted(cpus),sorted(irqs)
    def prepare(self):
        if os.geteuid()!=0:raise ValueError('Local administrator required')
        for pkg in (PACKAGE,'irqbalance'):
            if cmd('/usr/bin/dpkg-query','-W','-f=${Status}',pkg,check=False)!='install ok installed':raise ValueError(pkg+' is not installed')
        if cmd('/usr/bin/systemd-detect-virt','--container',check=False) not in ('','none'):raise ValueError('Native host required')
        safe_dir(self.state,True)
        safe_dir(self.drop.parent)
        for item in self.drop.parent.iterdir():
            if item!=self.drop:raise ValueError('Another service configuration owner is present')
        # Reject modified native config rather than silently discard it.
        checked_default=False
        for line in cmd('/usr/bin/dpkg-query','-W','-f=${Conffiles}','irqbalance').splitlines():
            bits=line.split()
            if bits[:1]==['/etc/default/irqbalance']:
                checked_default=True
                import hashlib
                data=read_owned(Path(bits[0]))
                if data is None or hashlib.md5(data.encode(),usedforsecurity=False).hexdigest()!=bits[1]:raise ValueError('Native irqbalance configuration has local changes; review manually')
        if not checked_default and Path('/etc/default/irqbalance').exists():raise ValueError('Untracked native configuration')
        if not Path('/usr/sbin/irqbalance').is_file():raise ValueError('Native binary missing')
        # Reject overrides or replacements outside our one managed drop-in.
        props=self.properties()
        if props['LoadState']!='loaded' or props['FragmentPath'] not in ('/usr/lib/systemd/system/irqbalance.service','/lib/systemd/system/irqbalance.service'):raise ValueError('Unexpected native unit')
        if any(p!=str(self.drop) for p in props['DropInPaths'].split()):raise ValueError('Another service configuration owner is present')
        if props['UnitFileState'] not in ('enabled','disabled'):raise ValueError('Unsupported native enablement state')
        if props['ActiveState'] not in ('active','inactive','failed'):raise ValueError('Service transition in progress')
        parse(read_owned(self.drop))
    def properties(self):
        keys=['LoadState','FragmentPath','DropInPaths','UnitFileState','ActiveState']
        data=cmd('/usr/bin/systemctl','show',UNIT,*['-p'+k for k in keys]);return dict(x.split('=',1) for x in data.splitlines())
    def snapshot(self):
        p=self.properties()
        return dict(config=read_owned(self.drop),enabled=p['UnitFileState']=='enabled',active=p['ActiveState']=='active')
    def apply(self,target):
        atomic(self.drop,target['config'],0o644)
        cmd('/usr/bin/systemctl','daemon-reload')
        cmd('/usr/bin/systemctl','enable' if target['enabled'] else 'disable',UNIT)
        cmd('/usr/bin/systemctl','restart' if target['active'] else 'stop',UNIT)
        if target['active']:
            time.sleep(2)
        if self.snapshot()!=target:raise ValueError('Native service did not reach requested state')
    def status(self):
        cpus,irqs=self.facts();snap=self.snapshot()
        s=parse(snap['config']) or dict(enabled=snap['enabled'],deepestcache=2,interval=10,banned_cpulist=[],banirq=[],debug=False)
        s['enabled']=snap['enabled']
        return dict(settings=s,active=snap['active'],managed=snap['config'] is not None,cpus=cpus,irqs=irqs,interrupt_totals=interrupt_sample())


class Transaction:
    """Durable before-image, one lock, explicit restore; failed applies restore native state."""
    def __init__(self,backend):self.b=backend;self.journal=backend.state/'irqbalance.json'
    def do(self,action,settings=None):
        self.b.prepare()
        with (self.b.state/'lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            self.b.prepare()
            raw=read_owned(self.journal);last=json.loads(raw) if raw else None
            current=self.b.snapshot()
            if action=='status':return {**self.b.status(),'rollback_available':bool(last),'recovery_pending':bool(last and last['pending'])}
            if action=='rollback':
                if not last:raise ValueError('No saved transaction')
                if not last['pending'] and last['after']!=current:raise ValueError('External changes detected; rollback refused')
                self.b.apply(last['before']);atomic(self.journal,None);return self.b.status()
            if action not in ('apply','restore-native'):raise ValueError('Unknown control operation')
            if last and last['pending']:raise ValueError('Interrupted transaction: restore previous state first')
            if action=='restore-native':
                if current['config'] is None:raise ValueError('Native defaults already active')
                target={**current,'config':None}
            else:
                s=validate(settings,*self.b.facts())
                target=dict(config=render(s),enabled=s['enabled'],active=s['enabled'])
            record=dict(before=current,after=target,pending=True)
            atomic(self.journal,json.dumps(record))
            try:
                self.b.apply(target)
                record['pending']=False;atomic(self.journal,json.dumps(record))
            except Exception as error:
                try:self.b.apply(current);atomic(self.journal,raw)
                except Exception as restore:raise ValueError('Apply failed; recovery required: '+str(restore)) from error
                raise ValueError('Apply failed; prior configuration restored: '+str(error)) from error
            return self.b.status()


def dispatch(req):
    if not isinstance(req,dict) or req.get('package')!=PACKAGE or req.get('operation') not in ('status','apply','rollback','restore-native'):raise ValueError('Unreviewed app or operation')
    if set(req)!=({'action','package','operation','settings'} if req['operation']=='apply' else {'action','package','operation'}):raise ValueError('Unexpected request fields')
    return Transaction(NativeIRQ()).do(req['operation'],req.get('settings'))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation',choices=['status','apply','rollback','restore-native'])
    args=parser.parse_args();req=dict(action='control',package=PACKAGE,operation=args.operation)
    if args.operation=='apply':
        import sys
        data=sys.stdin.read(8193)
        if len(data)>8192:raise SystemExit('Settings too large')
        req['settings']=json.loads(data)
    try:print(json.dumps(dispatch(req)))
    except (ValueError,OSError,subprocess.SubprocessError) as e:raise SystemExit(str(e))
if __name__=='__main__':main()
