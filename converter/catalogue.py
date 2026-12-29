"""Curated hardware-specific catalogue metadata kept separate from upstream records."""
import csv,json
from pathlib import Path
CATEGORIES=['Network','Wireless','5G and LTE','VPN','Firewall','DNS and DHCP','System','Monitoring','Storage','Multimedia','Utilities','Services','Themes']
def recommendations(rows):
    by_name={}
    for row in rows:
        by_name.setdefault(row['name'],[]).append(row)
    result=[]
    with Path('manifests/recommended.tsv').open() as stream:
        for item in csv.DictReader(stream,delimiter='\t'):
            matches=by_name.get(item['id'],[])
            best=next((x for x in matches if x['status']=='built'),matches[0] if matches else None)
            item['status']='built' if best and best['status']=='built' else ('planned' if item['owner']=='Axion-LuCI' else 'external-owner')
            item['sources']=[dict(repo=x['repo'],url=x['url'],license=x['license'],commit=x['commit']) for x in matches]
            item['source_count']=len(matches)
            if item['status']=='built':
                item.update(package=best['package'],adapter=best['adapter'],deb_version=best['deb_version'],scope=best['scope'],observer_profile=best.get('observer_profile'),full_port_status='not validated')
            item['image_tile']=13 if item['id']=='luci-app-fancontrol' else 14 if item['id']=='hardware' else CATEGORIES.index(item['category'])
            result.append(item)
    return result
