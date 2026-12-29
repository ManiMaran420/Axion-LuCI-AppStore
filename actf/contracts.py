"""Generate one auditable capability contract per discovered application."""
import re
from collections import defaultdict
from pathlib import Path
import json,csv
FILE_OP=re.compile(r"""\b(?:fs\.(read(?:_direct)?|write|stat|list|remove|exec)|(?:uci|ubus|rpc)\.(get|set|add|delete|commit|apply|call|declare)|(?:poll|L\.poll)\.(add|remove))\s*\(""")
PATH=re.compile(r"""['"](/(?:etc|proc|sys|dev|run|var|usr|tmp|lib|boot)/[A-Za-z0-9_./{}:@%+-]{1,160})['"]""")
RPC=re.compile(r"""\b(?:object|method)\s*:\s*['"]([a-zA-Z0-9_.-]{1,80})['"]""")
REGISTRY=json.loads(Path('manifests/kernel-capabilities.json').read_text())
INFERRED={
 'luci-proto-modemmanager':['kmod-usb-net-cdc-mbim','kmod-usb-net-qmi-wwan','kmod-usb-serial-option','kmod-usb-wdm'],
 'luci-proto-mbim':['kmod-usb-net-cdc-mbim','kmod-usb-wdm'],
 'luci-proto-qmi':['kmod-usb-net-qmi-wwan','kmod-usb-wdm'],
 'luci-app-fancontrol':['board-thermal','board-fan'],
 'luci-app-sqm':['net-cake','net-fq-codel','kmod-ifb','kmod-sched-core'],
 'luci-app-firewall':['kmod-nft-core','net-conntrack'],
 'luci-proto-wireguard':['kmod-wireguard'],
 'luci-proto-openvpn':['kmod-tun'],
 'luci-app-openvpn-server':['kmod-tun'],
 'luci-app-tailscale-community':['kmod-tun'],
 'luci-app-docker':['container-network','net-bridge','net-conntrack'],
 'luci-app-dockerman':['container-network','net-bridge','net-conntrack'],
 'luci-app-diskman':['board-emmc','kmod-nvme','fs-ext4'],
 'luci-app-nfs':['fs-nfs'],
 'luci-app-samba4':['net-bridge'],
 'luci-proto-vxlan':['net-vxlan'],
 'luci-proto-gre':['net-gre'],
 'luci-proto-ipip':['net-ipip'],
}
STAGES=['source','dependencies','read_access','write_access','rpc','services','drivers','live_monitor','control','security','conflicts','rollback','browser','performance','lifecycle','certification']
def details(row,root=Path('cache')):
    repo=root/row['repo']; app=repo/row['path']
    result={'literal_paths':[], 'operation_candidates':[], 'rpc_labels':[], 'scanned':0,'truncated':False}
    if not app.is_dir() or not app.resolve().is_relative_to(repo.resolve()):return result
    paths=set();ops=set();rpc=set()
    for f in sorted(app.rglob('*')):
        if f.is_symlink() or not f.is_file() or not f.resolve().is_relative_to(app.resolve()):continue
        rel=f.relative_to(app)
        if 'po' in rel.parts or f.suffix not in ('.js','.lua','.uc','.json','.sh') and '/init.d/' not in '/'+rel.as_posix():continue
        if result['scanned']>=150:result['truncated']=True;break
        try:
            with f.open('rb') as stream:raw=stream.read(131073)
        except OSError:result['truncated']=True;continue
        if len(raw)>131072:result['truncated']=True
        data=raw[:131072].decode(errors='replace');result['scanned']+=1
        paths.update(PATH.findall(data));rpc.update(RPC.findall(data))
        for match in FILE_OP.finditer(data):ops.add(next(x for x in match.groups() if x))
    result.update(literal_paths=sorted(paths)[:120],operation_candidates=sorted(ops),rpc_labels=sorted(rpc)[:120])
    return result
def generate(rows,apps):
    rec={r['id']:r for r in csv.DictReader(Path('manifests/recommended.tsv').open(),delimiter='\t')}
    groups=defaultdict(list)
    for row in rows:
        static=details(row)
        groups[row['name']].append({'repo':row['repo'],'commit':row['commit'],'path':row['path'],'license':row['license'],
            'dependencies':row.get('dependency_review',[]),'static':static,'kernel':sorted(row.get('drivers',{}))})
    result=[]
    for app in apps:
        name=app['name'];sources=groups[name]
        explicit=sorted({k for r in sources for k in r['kernel']})
        inferred=INFERRED.get(name,[])
        # These are capability candidates, not an authorization to change kernel configuration.
        if any(x in name for x in ('wifi','wlan','wifischedule','usteer','dawn','travelmate')):inferred=[*inferred,'kmod-mt7915e','kmod-mac80211','kmod-cfg80211']
        if any(x in name for x in ('sms','modemband','3ginfo','quectel','qmi','mbim','modemmanager')):inferred=[*inferred,'kmod-usb-serial-option']
        kernel=sorted(set(explicit+inferred))
        stages={s:'pending' for s in STAGES}
        stages['source']='static-candidate-scan' if all(x['static']['scanned'] for x in sources) else 'incomplete-source-scan'
        stages['dependencies']='candidate-map'
        stages['drivers']='candidate-map' if all(k in REGISTRY for k in kernel) else 'unmapped'
        stages['read_access']=stages['write_access']=stages['rpc']='static-candidates; dynamic review pending'
        if app.get('scope')=='native-observer':stages['live_monitor']='observer only'
        if app.get('control')=='irqbalance':
            stages.update(control='native adapter; CI and board evidence required',write_access='reviewed dedicated systemd drop-in',rollback='native transaction; CI and board evidence required')
        result.append(dict(name=name,owner=rec.get(name,{}).get('owner','review required'),scope=app.get('scope','unported'),
            package=app.get('package') if app.get('status')=='built' else None,control_adapter=app.get('control'),explicit_kmods=explicit,inferred_capabilities=sorted(set(inferred)),
            required_capabilities={k:REGISTRY.get(k) for k in kernel},sources=sources,stages=stages,full_port_certified=False))
    return result
