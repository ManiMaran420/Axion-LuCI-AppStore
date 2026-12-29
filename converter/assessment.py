"""Conservative dependency inventory for every discovered source variant."""
import re,json,subprocess
from pathlib import Path
MAPPING=json.loads(Path('manifests/dependencies.json').read_text())
DRIVERS=json.loads(Path('manifests/drivers.json').read_text())
ALIASES={
 'ip':'iproute2','ip-full':'iproute2','ip-bridge':'iproute2','tc':'iproute2','ethtool-full':'ethtool','wpad':'hostapd',
 'dnsmasq-full':'dnsmasq','unbound-daemon':'unbound','samba4-server':'samba','ksmbd-server':'ksmbd-tools',
 'nfs-utils':'nfs-common','nfs-kernel-server-utils':'nfs-kernel-server','dockerd':'docker.io','docker':'docker.io','docker-compose':'docker-compose-v2',
 'openssl-util':'openssl','ca-bundle':'ca-certificates','certtool':'gnutls-bin','wget-any':'wget','wget-ssl':'wget',
 'mount-utils':'mount','blkid':'util-linux','lsblk':'util-linux','getopt':'util-linux','coreutils-base64':'coreutils','coreutils-nohup':'coreutils','coreutils-timeout':'coreutils',
 'exfat-fsck':'exfatprogs','exfat-mkfs':'exfatprogs','cpufreq':'linux-cpupower','rrdtool1':'rrdtool','node':'nodejs','radicale3':'radicale',
 'openvpn-openssl':'openvpn','openvpn-easy-rsa':'easy-rsa','shairport-sync-openssl':'shairport-sync','qbittorrent':'qbittorrent-nox',
 'nut-upsc':'nut-client','nut-upscmd':'nut-client','nut-upsmon':'nut-client','nut-web-cgi':'nut-cgi',
 'rp-pppoe-server':'pppoe','rp-pppoe-relay':'pppoe','rp-pppoe-common':'pppoe',
 'ddns-scripts':'ddclient','sqm-scripts':'iproute2','netifd':'network-manager','firewall4':'nftables','uci-firewall':'nftables',
 'odhcp6c':'network-manager','odhcpd':'dnsmasq','sms-tool':'modemmanager','modemband':'modemmanager','quectel-cm':'modemmanager',
 'collectd-mod-rrdtool':'collectd-core','collectd-mod-cpu':'collectd-core','collectd-mod-interface':'collectd-core',
 'collectd-mod-load':'collectd-core','collectd-mod-memory':'collectd-core','collectd-mod-network':'collectd-core',
 'libpthread':'libc6','librt':'libc6','ldd':'libc-bin','zlib':'zlib1g','libopenssl':'libssl3t64','libreadline':'libreadline8t64','libncurses':'libncurses6',
}
ADAPTERS={'netifd','firewall4','uci-firewall','odhcp6c','odhcpd','sqm-scripts','ddns-scripts','sms-tool','modemband','quectel-cm','wpad'}
TOKEN=re.compile(r'^[a-z0-9][a-z0-9+.-]*$')
def classify(raw):
    token=raw.lstrip('+')
    if not raw.startswith('+'):return dict(raw=raw,kind='build-condition',candidate=None)
    conditional=':' in token
    name=token.rsplit(':',1)[-1]
    if not TOKEN.fullmatch(name):return dict(raw=raw,kind='unparsed',candidate=None)
    item=dict(raw=raw,name=name,conditional=conditional)
    if name.startswith('kmod-'):return dict(item,kind='armbian-driver-review',candidate=None,modules=DRIVERS.get(name,[]))
    if name.startswith(('luci-','rpcd','ucode','libuci')) or name in ('jshn','cgi-io','jsonfilter','iwinfo'):
        return dict(item,kind='compatibility-adapter',candidate=MAPPING.get(name))
    candidate=ALIASES.get(name,MAPPING.get(name,name))
    return dict(item,kind='native-adapter' if name in ADAPTERS else 'apt-candidate',candidate=candidate)
def assess(rows):
    for r in rows:r['dependency_review']=[classify(x) for x in r['dependencies'].split()]
    names=sorted({x['candidate'] for r in rows for x in r['dependency_review'] if x.get('candidate') and TOKEN.fullmatch(x['candidate'])})
    available=set()
    # Noble ARM64 CI populates the native package index first. This is package-name availability, not dependency solving.
    for i in range(0,len(names),100):
        p=subprocess.run(['apt-cache','show',*names[i:i+100]],capture_output=True,text=True,timeout=60)
        available.update(re.findall(r'^Package: ([a-z0-9+.-]+)$',p.stdout,re.M))
    for r in rows:
        for x in r['dependency_review']:
            if x.get('candidate'):x['indexed_on_build_host']=x['candidate'] in available
    return {'candidates':len(names),'indexed':len(available.intersection(names))}
def unique(rows):
    groups={}
    for r in rows:groups.setdefault(r['name'],[]).append(r)
    result=[]
    for name,variants in sorted(groups.items()):
        best=next((x for x in variants if x['status']=='built'),variants[0])
        entry={**best,'sources':[dict(repo=x['repo'],url=x['url'],license=x['license'],commit=x['commit'],dependency_review=x['dependency_review'],source_audit=x.get('source_audit')) for x in variants]}
        entry['full_port_status']='not validated'
        result.append(entry)
    return result
