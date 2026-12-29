#!/usr/bin/python3 -I
"""Interactive, loopback-only administrator session."""
import http.server, json, os, secrets, socket, subprocess, sys, time,tempfile,shutil
from pathlib import Path
ROOT=Path('/usr/lib/axion')
sys.path.insert(0,str(ROOT))
from axion import probe
from observer import observe
from control import dispatch as control_dispatch
from apt_sources import curate,apt_options

rows=json.loads((ROOT/'catalog.json').read_text())
apps=json.loads((ROOT/'apps.json').read_text())
recommended=json.loads((ROOT/'recommended.json').read_text())
allowed={r['package']:r['adapter'] for r in rows if r['status']=='built'}
host='127.0.0.1:18861'
token=secrets.token_urlsafe(24)
logs=[]
APT_OPTIONS=[]
def output(*args):
    return subprocess.run(args,capture_output=True,text=True,timeout=15).stdout.strip()

def versions(pkg):
    return list(dict.fromkeys(l.split('|')[1].strip() for l in output('/usr/bin/apt-cache',*APT_OPTIONS,'madison',pkg).splitlines() if '|' in l))

def current(pkg):
    info=output('/usr/bin/dpkg-query','-W','-f=${Status} ${Version}',pkg)
    return info.split()[-1] if info.startswith('install ok installed ') else ''

def package_state():
    result={p:dict(installed='',versions=[]) for p in allowed}
    if not result:return result
    entries=output('/usr/bin/dpkg-query','-W','-f=${Package}\t${Status}\t${Version}\n',*result)
    for line in entries.splitlines():
        bits=line.split('\t')
        if len(bits)==3 and bits[0] in result and bits[1]=='install ok installed':result[bits[0]]['installed']=bits[2]
    for line in output('/usr/bin/apt-cache',*APT_OPTIONS,'madison',*result).splitlines():
        bits=[x.strip() for x in line.split('|')]
        if len(bits)>=2 and bits[0] in result and bits[1] not in result[bits[0]]['versions']:result[bits[0]]['versions'].append(bits[1])
    return result

def inspect(name):
    if allowed.get(name)!='observer' or not current(name): raise ValueError('Observer is not installed')
    path=ROOT/'observers'/(name+'.json')
    return observe(json.loads(path.read_text()))

def transaction(request):
    name=request['package']
    if request.get('action')=='remove' and name=='axion-luci-app-irqbalance' and Path('/etc/systemd/system/irqbalance.service.d/90-axion.conf').exists():raise ValueError('Restore native configuration before removing the control port')
    if name not in allowed: raise ValueError('Unknown package')
    if request['action']=='remove':
        if not current(name): raise ValueError('Not installed')
        args=['remove',name]
    elif request['action']=='install' and request['version'] in versions(name):
        args=['--allow-downgrades','install',name+'='+request['version']]
    else: raise ValueError('Unavailable version or action')
    cmd=['/usr/bin/apt-get',*APT_OPTIONS,'--no-install-recommends',*(['--no-remove'] if request['action']=='install' else []),*args]
    plan=subprocess.run(cmd[:1]+['-s']+cmd[1:],capture_output=True,text=True,check=True)
    for line in plan.stdout.splitlines():
        if line.startswith(('Remv ','Inst ','Purg ')) and line.split()[1].split(':')[0]!=name:
            raise ValueError('Additional package changes require manual APT review')
    result=subprocess.run(cmd[:1]+['-y']+cmd[1:],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    return str(result.returncode)+' '+result.stdout[-3000:]

class Store(http.server.BaseHTTPRequestHandler):
    def send(self,data,kind='application/json'):
        self.send_response(200)
        self.send_header('Content-Type',kind if kind.startswith('image/') else kind+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.headers.get('Host')!=host: return self.send_error(403)
        if self.path=='/categories.webp': return self.send((ROOT/'categories.webp').read_bytes(),'image/webp')
        if self.path=='/': return self.send((ROOT/'index.html').read_bytes(),'text/html')
        for fn in allowed.values():
            if self.path=='/'+fn+'.js' and (ROOT/(fn+'.js')).exists():
                return self.send((ROOT/(fn+'.js')).read_bytes(),'application/javascript')
        self.send_error(404)
    def do_POST(self):
        if (self.path!='/api' or self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host
            or not secrets.compare_digest(self.headers.get('Authorization','').encode(),token.encode())):
            return self.send_error(403)
        try:
            n=int(self.headers['Content-Length'])
            if not 0<n<=8192: raise ValueError()
            data=self.rfile.read(n)
            req=json.loads(data)
            if req['action']=='inspect':
                return self.send(json.dumps(inspect(req['package'])).encode())
            if req['action']=='control':
                client.send(data)
                return self.send(client.recv(65536))
            if req['action']!='list':
                client.send(data)
                logs.append(client.recv(16384).decode())
            state=package_state()
            self.send(json.dumps(dict(rows=apps,recommended=recommended,state=state,logs=logs[-10:],irq=probe('irq'),disk=probe('disk'))).encode())
        except (ValueError,TypeError,KeyError,subprocess.SubprocessError): self.send_error(400)

if __name__=='__main__':
    os.environ.clear()
    os.environ.update(PATH='/usr/sbin:/usr/bin:/sbin:/bin',LC_ALL='C',DEBIAN_FRONTEND='noninteractive')
    os.chdir('/')
    trusted=Path(tempfile.mkdtemp(prefix='axion-apt-'))
    try: channels=curate(trusted)
    except (OSError,ValueError) as e:
        shutil.rmtree(trusted);raise SystemExit('Axion APT trust configuration refused: '+str(e))
    APT_OPTIONS=apt_options(trusted)
    server,client=socket.socketpair(type=socket.SOCK_SEQPACKET)
    httpd=http.server.HTTPServer(('127.0.0.1',18861),Store)
    print('http://'+host+'  Session key (15 minutes):',token,flush=True)
    if os.fork():
        client.close()
        httpd.server_close()
        while data:=server.recv(8193):
            request=None
            try:
                request=json.loads(data)
                if request.get('action')=='control':
                    answer=json.dumps({'ok':True,'result':control_dispatch(request)})
                else: answer=transaction(request)
            except Exception as e:
                answer=json.dumps({'ok':False,'error':str(e)}) if isinstance(request,dict) and request.get('action')=='control' else 'Refused: '+str(e)
            server.send(answer.encode()[:65000])
        os.wait()
        shutil.rmtree(trusted)
    else:
        server.close()
        if os.getuid()==0:
            os.setgroups([])
            os.setgid(65534)
            os.setuid(65534)
        httpd.timeout=2
        end=time.monotonic()+900
        while time.monotonic()<end: httpd.handle_request()
