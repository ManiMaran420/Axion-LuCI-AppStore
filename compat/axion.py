"""Read-only native probes. Never start, stop or reconfigure a service."""
import json, subprocess, shutil
from pathlib import Path

def read(path):
    try: return Path(path).read_text()[:262144]
    except OSError: return None

PROBES={
 'disk':['lsblk','-Jdo','NAME,TRAN,ROTA,RM,VENDOR,MODEL'],
 'network':['networkctl','list','--no-pager'],
 'nm':['nmcli','-t','device','status'],
 'firewall':['nft','list','tables'],
 'modems':['mmcli','-L','-J'],
 'qmi':['qmicli','--version'],'mbim':['mbimcli','--version'],
 'uci':['/opt/axion-luci/bin/uci','-c','/etc/axion-luci/config','show','system'],
 'ubus':['/opt/axion-luci/bin/ubus','-s','/run/axion-luci/ubus.sock','list'],
 'rpcd':['/opt/axion-luci/bin/ubus','-s','/run/axion-luci/ubus.sock','-v','list','session'],
 'ucode':['/opt/axion-luci/bin/ucode','-e','print(1)'],'lua':['lua','-v']
}
def probe(key):
    if key=='irq': return read('/proc/interrupts')
    if key=='thermal': return {p.parent.name:read(p) for p in Path('/sys/class/thermal').glob('thermal_zone*/temp')}
    try: return subprocess.check_output(PROBES[key],timeout=4,text=True,stderr=subprocess.DEVNULL)
    except (OSError,subprocess.SubprocessError): return None

if __name__=='__main__':
    print(json.dumps({k:probe(k) is not None for k in [*PROBES,'irq','thermal']}))
