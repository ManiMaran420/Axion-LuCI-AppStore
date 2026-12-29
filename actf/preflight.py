"""Axion ACTF target report. No kernel module load, network change or device write."""
import argparse,gzip,json,os,re,shutil,subprocess,tempfile,time
from pathlib import Path
from platform import release,machine
from datetime import datetime,timezone

BASE=Path('/usr/lib/axion/actf')
DEST=Path('/var/lib/axion-actf')
def read(path,limit=262144):
    try:
        with Path(path).open(errors='replace') as f:return f.read(limit).strip()
    except OSError:return None

def config(kernel):
    try:
        with gzip.open('/proc/config.gz','rt') as f:return f.read(4*1024*1024)
    except OSError:
        return read('/boot/config-'+kernel,4*1024*1024) or read('/lib/modules/'+kernel+'/build/.config',4*1024*1024) or ''

def module_key(path):
    return re.sub(r'\.ko(?:\.(?:xz|gz|zst))?$','',Path(path).name).replace('-','_')
class Kernel:
    def __init__(self,kernel):
        self.kernel=kernel
        self.cfg={m[1]:m[2] for m in re.finditer(r'^(CONFIG_[A-Z0-9_]+)=(y|m)$',config(kernel),re.M)}
        root=Path('/lib/modules')/kernel
        self.builtin={module_key(p) for p in (read(root/'modules.builtin',8*1024*1024) or '').splitlines()}
        self.installed={module_key(line.split(':',1)[0]) for line in (read(root/'modules.dep',16*1024*1024) or '').splitlines()}
        self.loaded={p.name for p in Path('/sys/module').glob('*')} if kernel==release() else set()
        self.cache={}
    def module(self,name):
        name=name.replace('-','_')
        if name in self.cache:return self.cache[name]
        if name in self.loaded:status='loaded'
        elif name in self.builtin:status='built-in'
        else:
            status='unverified'
            if shutil.which('modinfo'):
                try:
                    p=subprocess.run(['modinfo','-k',self.kernel,'-F','vermagic',name],capture_output=True,text=True,timeout=2)
                    if p.returncode==0 and p.stdout.split()[:1]==[self.kernel]:status='exact-kernel-module'
                except (OSError,subprocess.SubprocessError):pass
            if status=='unverified' and name in self.installed:status='indexed-vermagic-unverified'
        self.cache[name]=status;return status
    def capability(self,key,item):
        if not item:return {'status':'unmapped','config':{},'modules':{}}
        cfg={k:self.cfg.get(k,'unknown-or-disabled') for k in item['config']}
        modules={m:self.module(m) for m in item['modules']}
        firmware={p:any((Path('/lib/firmware')/(p+s)).is_file() for s in ('','.xz','.zst')) for p in item.get('firmware',[])}
        good={'loaded','built-in','exact-kernel-module'}
        # A Kconfig symbol with y and matching built-in/loaded evidence is preferred.
        # Config-only evidence is never taken as functional device validation.
        if cfg and all(v=='y' for v in cfg.values()) and (not modules or all(v in good for v in modules.values())):status='available-evidence'
        elif modules and all(v in good for v in modules.values()) and all(v in ('y','m','unknown-or-disabled') for v in cfg.values()):status='available-evidence'
        elif cfg and all(v=='y' for v in cfg.values()):status='configured-built-in-unconfirmed'
        else:status='missing-or-unverified'
        if firmware and not all(firmware.values()):status='missing-firmware'
        return dict(status=status,config=cfg,modules=modules,firmware=firmware)

def number(p):
    try:return int(read(p) or '')
    except ValueError:return None

def sample():
    # Aggregate counters only. No interface names, addresses, serial numbers or SSIDs.
    links=list(Path('/sys/class/net').glob('*'))
    physical=[p for p in links if (p/'device').exists()]
    def aggregate(stat):return sum(number(p/'statistics'/stat) or 0 for p in physical)
    temps=[number(p) for p in Path('/sys/class/thermal').glob('thermal_zone*/temp')]
    return dict(monotonic=round(time.monotonic(),3),rx_bytes=aggregate('rx_bytes'),tx_bytes=aggregate('tx_bytes'),
        physical_links=len(physical),links_up=sum(read(p/'operstate')=='up' for p in physical),
        thermal_millidegrees=[n for n in temps if n is not None])
def board():
    compat=read('/sys/firmware/devicetree/base/compatible') or ''
    emmc=Path('/sys/block/mmcblk0')
    nvme_blocks=[number(p/'size') for p in Path('/sys/block').glob('nvme*n*') if re.fullmatch(r'nvme\d+n\d+',p.name)]
    usb=any(read(p/'idVendor')=='2c7c' and read(p/'idProduct')=='0801' for p in Path('/sys/bus/usb/devices').glob('*'))
    ios=read('/sys/kernel/debug/mmc0/ios') or ''
    fields={}
    for line in ios.splitlines():
        if ':' in line:
            key,val=line.split(':',1)
            if key.strip() in ('clock','actual clock','bus width','timing spec','signal voltage'):fields[key.strip()]=val.strip()
    size=number(emmc/'size')
    return dict(bpi_r3_mini='bananapi,bpi-r3-mini' in compat,armbian=Path('/etc/armbian-release').exists(),
        architecture=machine(),kernel=release(),emmc_bytes=size*512 if size is not None else None,mmc_ios=fields,
        nvme_bytes=[x*512 for x in nvme_blocks if x is not None],nvme_apst=read('/sys/module/nvme_core/parameters/default_ps_max_latency_us'),
        wireless_phys=len(list(Path('/sys/class/ieee80211').glob('*'))),rm520_usb=usb,
        cdc_wdm=len(list(Path('/sys/class/usbmisc').glob('cdc-wdm*'))),tty_usb=len(list(Path('/sys/class/tty').glob('ttyUSB*'))),
        physical_validation='pending; diagnostic evidence only')
def installed():
    try:
        p=subprocess.run(['dpkg-query','-W','-f=${Package}\t${Status}\t${Version}\n','axion-*'],capture_output=True,text=True,timeout=10)
        return {parts[0]:parts[2] for line in p.stdout.splitlines() if len(parts:=line.split('\t'))==3 and parts[1]=='install ok installed'}
    except (OSError,subprocess.SubprocessError):return {}
def observer_health(packages,contracts,profile_dir=BASE.parent/'observers',budget=45):
    """Use installed, reviewed profiles only. Record availability, never raw values."""
    import sys
    sys.path.insert(0,str(BASE.parent))
    try:
        from observer import observe
    except ImportError:
        from compat.observer import observe # repository unit tests only
    cache={};results={};deadline=time.monotonic()+budget
    for a in contracts:
        package=a.get('package')
        if a.get('scope')!='native-observer' or not package or package not in packages:continue
        status={'status':'pending','package_checks':{},'service_checks':{},'probe_checks':{}}
        results[package]=status
        if time.monotonic()>=deadline:
            status['status']='budget-exhausted';continue
        try:
            if not re.fullmatch(r'axion-luci-(?:app|proto|theme)-[a-z0-9+.-]+-observer',package):raise ValueError('Invalid package name')
            profile=json.loads((profile_dir/(package+'.json')).read_text())
            observed=observe(profile,cache=cache,deadline=deadline)
            status['package_checks']={name:value.startswith('install ok installed ') for name,value in observed['packages'].items()}
            status['service_checks']={name:None if value is None else {k:value.get(k) for k in ('LoadState','ActiveState','SubState')} for name,value in observed['services'].items()}
            status['probe_checks']={key:('unavailable' if value is None else 'readable') for key,value in observed['observations'].items()}
            status['status']='read-only-exercised'
        except TimeoutError:status['status']='budget-exhausted'
        except (OSError,ValueError,TypeError,KeyError,AttributeError):status['status']='profile-error'
    return results

def control_evidence(app,packages):
    if app.get('control_adapter')!='irqbalance' or app.get('package') not in packages:return None
    # Diagnostics never call the write broker, read private settings, or start a service.
    try:
        native=subprocess.run(['/usr/bin/dpkg-query','-W','-f=${Status}','irqbalance'],capture_output=True,text=True,timeout=3).stdout=='install ok installed'
        state=subprocess.run(['/usr/bin/systemctl','show','-p','ActiveState','--value','irqbalance.service'],capture_output=True,text=True,timeout=3).stdout.strip()
    except (OSError,subprocess.SubprocessError):native=False;state='unknown'
    return {'native_dependency_installed':native,'service_active':state=='active','adapter_present':(BASE.parent/'control.py').is_file(),
        'managed_dropin_present':Path('/etc/systemd/system/irqbalance.service.d/90-axion.conf').is_file(),'live_write_test':'not performed by read-only preflight'}
def collect(contracts,registry,samples,interval,quick=False):
    k=Kernel(release());drivers={key:k.capability(key,value) for key,value in registry.items()}
    for a in contracts:
        for key in a['required_capabilities']:
            if key not in drivers:drivers[key]={'status':'unmapped'}
    packages=installed()
    history=[sample()]
    for _ in range(samples-1):
        time.sleep(interval);history.append(sample())
    observer_checks={} if quick else observer_health(packages,contracts)
    applications=[]
    for a in contracts:
        caps={key:drivers[key]['status'] for key in a['required_capabilities']}
        applications.append(dict(name=a['name'],scope=a['scope'],package=a['package'],installed_version=packages.get(a['package']),
            driver_candidates=caps,drivers_ready=all(v=='available-evidence' for v in caps.values()) if caps else None,
            full_port_certified=False,observer_test=observer_checks.get(a['package']),control_evidence=control_evidence(a,packages),read_write_control='requires individual functional test'))
    return dict(schema=2,observer_tests={'mode':'skipped' if quick else 'bounded cached native observations','exercised':sum(x['status']=='read-only-exercised' for x in observer_checks.values()),'pending':sum(x['status']!='read-only-exercised' for x in observer_checks.values())},generated_utc=datetime.now(timezone.utc).isoformat(),board=board(),driver_candidates=drivers,
        live_samples=history,packages=packages,applications=applications,certification='none; local read-only preflight')
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stdout',action='store_true',help='Print redacted JSON without persisting it')
    parser.add_argument('--samples',type=int,choices=range(2,6),default=2)
    parser.add_argument('--interval',type=int,choices=range(1,11),default=1)
    parser.add_argument('--quick',action='store_true',help='Skip per-application observer probes')
    args=parser.parse_args()
    contracts=json.loads((BASE/'contracts.json').read_text())
    registry=json.loads((BASE/'kernel-capabilities.json').read_text())
    data=json.dumps(collect(contracts,registry,args.samples,args.interval,args.quick),indent=2)+'\n'
    if args.stdout:print(data,end='');return
    if os.geteuid()!=0:parser.error('Run with sudo to update the protected local report, or use --stdout.')
    DEST.mkdir(mode=0o700,parents=True,exist_ok=True)
    if DEST.is_symlink() or DEST.stat().st_uid!=0 or DEST.stat().st_mode&0o077:raise SystemExit('Unsafe report directory')
    with tempfile.NamedTemporaryFile(mode='w',dir=DEST,delete=False) as f:
        f.write(data);name=f.name
        f.flush();os.fsync(f.fileno())
    os.replace(name,DEST/'latest.json')
    print(DEST/'latest.json')
if __name__=='__main__':main()
