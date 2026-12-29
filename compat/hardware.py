"""Observe the running kernel without loading modules or touching device settings."""
import json,shutil,subprocess,sys,os
from pathlib import Path
from platform import release,machine
base=Path(__file__).resolve().parent
drivers=json.loads((base/'drivers.json' if (base/'drivers.json').exists() else base.parent/'manifests/drivers.json').read_text())
def read(p):
    try:return Path(p).read_text().strip()
    except OSError:return None

def available(mod,kernel):
    if kernel==release() and Path('/sys/module',mod).is_dir():return True
    if not shutil.which('modinfo'):return False
    def field(name):
        return subprocess.run(['modinfo','-k',kernel,'-F',name,mod],text=True,capture_output=True).stdout.strip()
    return field('filename')=='(builtin)' or field('vermagic').split()[:1]==[kernel]

def check(deps,kernel):
    return {k:bool(drivers.get(k)) and all(available(m,kernel) for m in drivers[k]) for k in deps}

def report():
    sysfs=Path('/sys')
    links={n.name:dict(state=read(n/'operstate'),speed=read(n/'speed')) for n in (sysfs/'class/net').glob('*') if (n/'device').exists()}
    blocks={p.name:int(read(p/'size') or 0)*512 for p in (sysfs/'block').glob('*') if p.name.startswith(('mmcblk','nvme','sd'))}
    modem=any(read(d/'idVendor')=='2c7c' and read(d/'idProduct')=='0801' for d in (sysfs/'bus/usb/devices').glob('*'))
    kernels={release(),*(p.name for p in Path('/lib/modules').glob('*') if p.is_dir())}
    return dict(kernel=release(),arch=machine(),armbian=Path('/etc/armbian-release').exists(),
        model=read('/proc/device-tree/model'),links=links,wireless=[p.name for p in (sysfs/'class/ieee80211').glob('*')],
        rm520_usb=modem,mbim_or_qmi=bool(list(Path('/dev').glob('cdc-wdm*'))),storage=blocks,
        apst=read('/sys/module/nvme_core/parameters/default_ps_max_latency_us'),
        mmc_ios=read('/sys/kernel/debug/mmc0/ios'),thermal=[read(p) for p in sysfs.glob('class/thermal/thermal_zone*/temp')],
        offload_evidence=[p.name for p in sysfs.glob('module/*') if p.name in ('mtk_ppe','nf_flow_table','nft_flow_offload')],
        drivers={k:check(drivers,k) for k in sorted(kernels)},physical_validation='pending')

if __name__=='__main__':
    if len(sys.argv)>1:
        assert_args=sys.argv[1:]
        sys.exit(0 if machine()=='aarch64' and all(check(assert_args,release()).values()) else 1)
    print(json.dumps(report(),indent=2))
