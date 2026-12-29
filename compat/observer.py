"""Read-only native observations. No device writes, shell, or arbitrary commands."""
import json,re,subprocess
from pathlib import Path
from platform import release
from glob import glob

VALID=re.compile(r'[a-z0-9][a-z0-9+.-]*')
UNIT=re.compile(r'[A-Za-z0-9][A-Za-z0-9@_.-]*\.(?:service|socket)')
def run(*args):
    try:
        # Capture a bounded result and discard stderr, including possible diagnostic secrets.
        p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=3,check=True)
        return p.stdout[:32768].decode(errors='replace').strip()
    except (OSError,subprocess.SubprocessError):return None
def read(p):
    try:
        with Path(p).open(errors='replace') as stream:return stream.read(4096).strip()
    except OSError:return None
def parse_json(value):
    try:return json.loads(value or 'null')
    except (TypeError,ValueError):return None
def values(paths,fields):
    return {p.name:{f:read(p/f) for f in fields} for p in paths}

def modems():
    data=parse_json(run('/usr/bin/mmcli','-L','-J'))
    if not isinstance(data,dict):return None
    result=[]
    for path in (data.get('modem-list') or [])[:8]:
        if not isinstance(path,str) or not re.fullmatch(r'/org/freedesktop/ModemManager1/Modem/[0-9]+',path):continue
        d=parse_json(run('/usr/bin/mmcli','-m',path.rsplit('/',1)[1],'-J'))
        if not isinstance(d,dict):continue
        modem=d.get('modem') or {}
        generic=modem.get('generic') or {}
        cell=modem.get('3gpp') or {}
        result.append(dict(index=path.rsplit('/',1)[1],**{k:generic.get(k) for k in ('manufacturer','model','revision','state','access-technologies','signal-quality','current-bands','supported-bands','current-modes')},**{k:cell.get(k) for k in ('registration-state','operator-name')}))
    return {'detected':len(data.get('modem-list') or []),'readable':result}
def links():
    return values(Path('/sys/class/net').glob('*'),['operstate','carrier','speed','mtu'])
def traffic():
    return {p.name:{'rx_bytes':read(p/'statistics/rx_bytes'),'tx_bytes':read(p/'statistics/tx_bytes')} for p in Path('/sys/class/net').glob('*')}
def storage():
    return parse_json(run('/usr/bin/lsblk','-Jdo','NAME,TYPE,SIZE,ROTA,TRAN,MODEL'))
def load():
    return {'load':read('/proc/loadavg'),'memory':read('/proc/meminfo'),'uptime':read('/proc/uptime')}
def thermal():
    zones=values(Path('/sys/class/thermal').glob('thermal_zone*'),['type','temp'])
    fans={p.name:{x.name:read(x) for x in p.glob('fan*_input')} for p in Path('/sys/class/hwmon').glob('hwmon*')}
    return {'thermal_millidegrees_c':zones,'fan_rpm':fans}
def usbdrivers():
    return {k:Path('/sys/module',k).is_dir() or Path('/sys/bus/usb/drivers',k).is_dir() for k in ('cdc_mbim','qmi_wwan','cdc_wdm','option','usbserial')}
def wifi():
    return {'phy':[p.name for p in Path('/sys/class/ieee80211').glob('*')],'interfaces':[p.name for p in Path('/sys/class/net').glob('*') if (p/'wireless').exists()],'link status':links()}
def os_info():
    return {'kernel':release(),'release':read('/etc/os-release'),'armbian':Path('/etc/armbian-release').exists()}
def cpufreq():
    return values(Path('/sys/devices/system/cpu/cpufreq').glob('policy*'),['scaling_cur_freq','scaling_governor','scaling_min_freq','scaling_max_freq'])
def command(*args):return lambda:run(*args)
PROBES={
 'modem':modems,'links':links,'traffic':traffic,'storage':storage,'load':load,'thermal':thermal,'usbdrivers':usbdrivers,
 'wifi':wifi,'os':os_info,'cpufreq':cpufreq,
 'wired':command('/usr/bin/nmcli','-t','-f','DEVICE,TYPE,STATE','device','status'),
 'neighbors':command('/usr/sbin/ip','neigh','show'),
 'xfrm':lambda:read('/proc/net/xfrm_stat'), # counters only, never ip xfrm state (keys)
 'leds':lambda:values(Path('/sys/class/leds').glob('*'),['brightness','max_brightness','trigger']),
 'audio':lambda:read('/proc/asound/cards'),
 'printer':lambda:[p.name for p in Path('/sys/class/usbmisc').glob('lp*')],
 'video':lambda:[p.name for p in Path('/sys/class/video4linux').glob('video*')],
 'routes':command('/usr/sbin/ip','route','show'),
 'rules':command('/usr/sbin/ip','rule','show'),
 'ipv6':command('/usr/sbin/ip','-6','route','show'),
 'qdisc':command('/usr/sbin/tc','-s','qdisc','show'),
 'wireguard':command('/usr/bin/wg','show','interfaces'),
 'firewall':command('/usr/sbin/nft','list','tables'),
 'lldp':command('/usr/sbin/lldpcli','show','neighbors','details'),
 'dns':command('/usr/bin/resolvectl','status'),
 'time':command('/usr/bin/timedatectl','status'),
 'vnstat':command('/usr/bin/vnstat','--json','s'),
 'serial':lambda:[p.name for p in Path('/dev').glob('ttyUSB*')]+[p.name for p in Path('/dev').glob('ttyACM*')]
}
def observe(profile,cache=None,deadline=None):
    packages=profile['packages'];units=profile['units'];probes=profile['probes']
    if not all(VALID.fullmatch(x) for x in packages) or not all(UNIT.fullmatch(x) for x in units) or not all(x in PROBES for x in probes):
        raise ValueError('Unapproved observation profile')
    import time
    cache={} if cache is None else cache
    def once(kind,key,fn):
        ck=(kind,key)
        if ck not in cache:
            if deadline is not None and time.monotonic()>=deadline:raise TimeoutError('Observer budget exhausted')
            cache[ck]=fn()
        return cache[ck]
    result={'scope':'Native read-only observer. No upstream configuration features or hardware certification.','packages':{},'services':{},'observations':{}}
    for p in packages:
        raw=once('package',p,lambda:run('/usr/bin/dpkg-query','-W','-f=${Status} ${Version}',p))
        result['packages'][p]=raw if raw and raw.startswith('install ok installed ') else 'not installed'
    for u in units:
        raw=once('unit',u,lambda:run('/usr/bin/systemctl','show','--no-pager','--property=LoadState,ActiveState,SubState',u))
        result['services'][u]=dict(x.split('=',1) for x in raw.splitlines() if '=' in x) if raw else None
    for p in probes:
        try:result['observations'][p]=once('probe',p,PROBES[p])
        except TimeoutError:raise
        except (OSError,TypeError,ValueError,AttributeError):result['observations'][p]=None
    return result
