"""Inventory OpenWrt-specific source surfaces without executing upstream code."""
from pathlib import Path
import re,csv
RULES={
 'uci':r"\buci\b|/etc/config/",
 'ubus_rpc':r"\bubus\b|\brpc\.declare\b|\brpcd\b",
 'file_access':r"\bfs\.(?:read|write|list|exec|stat|remove)\b|\bio\.open\b",
 'process_execution':r"\b(?:fs\.exec|sys\.exec|luci\.sys\.call|os\.execute|subprocess)\b|/bin/(?:sh|ash)",
 'procd_service':r"\bprocd\b|/etc/init\.d/|/lib/functions\.sh",
 'network_ownership':r"\bnetifd\b|/etc/config/network|\bnetwork\.interface\b|\bifup\b|\bifdown\b",
 'firewall_ownership':r"\bfirewall4\b|\bfw4\b|/etc/config/firewall|\biptables\b|\bnft\b",
 'package_manager':r"\bopkg\b|\bapk\s+(?:add|del|upgrade)\b",
 'boot_kernel':r"\b(?:sysupgrade|mtd|ubiformat|flashcp|fw_setenv|insmod|modprobe|rmmod)\b|/dev/mtd|/lib/modules/",
 'hardware_access':r"/sys/|/dev/|/proc/|\biwinfo\b|\buqmi\b|\bumbim\b",
 'storage_mutation':r"\b(?:mkfs|parted|fdisk|umount|mount|wipefs|dd)\b",
 'acl':r"\b(?:acl\.d|acl|access)\b"
}
PATTERNS={k:re.compile(v,re.I) for k,v in RULES.items()}
EXTENSIONS={'.js','.lua','.uc','.json','.sh','.conf','.htm','.html','.css'}
def audit(row,root=Path('cache')):
    repo=root/row['repo']; app=repo/row['path']
    if not app.is_dir() or not app.resolve().is_relative_to(repo.resolve()):
        return dict(status='source unavailable',scanned=0,surfaces={},truncated=False)
    surfaces={};scanned=0;truncated=False
    for path in sorted(app.rglob('*')):
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(app.resolve()):continue
        rel=path.relative_to(app).as_posix()
        if 'po' in path.relative_to(app).parts or 'node_modules' in path.parts:continue
        if not (path.suffix in EXTENSIONS or path.name=='Makefile' or '/init.d/' in '/'+rel or '/uci-defaults/' in '/'+rel):continue
        if scanned>=150:truncated=True;break
        try:
            with path.open('rb') as f:raw=f.read(131073)
        except OSError:truncated=True;continue
        if len(raw)>131072:truncated=True
        data=raw[:131072].decode(errors='replace');scanned+=1
        for key,pattern in PATTERNS.items():
            if pattern.search(data):
                surface=surfaces.setdefault(key,{'file_count':0,'examples':[]})
                surface['file_count']+=1
                if len(surface['examples'])<8:surface['examples'].append(rel)
    return dict(status='static scan; human review required',scanned=scanned,surfaces=surfaces,truncated=truncated)
def queue(apps):
    with Path('manifests/recommended.tsv').open() as stream:recommended={r['id']:r for r in csv.DictReader(stream,delimiter='\t')}
    tasks=[]
    for a in apps:
        item=recommended.get(a['name'],{})
        features=list(a.get('source_audit',{}).get('surfaces',{}))
        required=['native backend and integration tests','verify source license and dependencies']
        if 'uci' in features:required.append('native configuration owner and UCI adapter')
        if 'ubus_rpc' in features or 'process_execution' in features or 'file_access' in features:required.append('bounded RPC and filesystem/command policy')
        if 'procd_service' in features:required.append('review systemd unit or existing service')
        if 'network_ownership' in features or 'firewall_ownership' in features:required.append('single network owner, rollback and recovery')
        if 'boot_kernel' in features:required.append('block direct boot/kernel/firmware mutations; Armbian only')
        if 'storage_mutation' in features:required.append('Nexus Hub ownership and destructive-operation protection')
        if a.get('drivers'):required.append('Armbian driver capability check')
        if a['name'].startswith('luci-theme-'):required.append('Axion-LuCI template and browser compatibility')
        tasks.append(dict(name=a['name'],priority=item.get('priority','backlog'),owner=item.get('owner','review required'),scope=a.get('scope','unported'),surfaces=features,requirements=required,full_port_status='not validated'))
    return sorted(tasks,key=lambda x:({'core':0,'optional':1,'backlog':2}[x['priority']],x['name']))
