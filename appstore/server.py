#!/usr/bin/python3 -I
"""Interactive, loopback-only administrator session."""
import http.server, json, os, secrets, socket, subprocess, sys, time
from pathlib import Path
ROOT=Path('/usr/lib/axion')
sys.path.insert(0,str(ROOT))
from axion import probe

rows=json.loads((ROOT/'catalog.json').read_text())
recommended=json.loads((ROOT/'recommended.json').read_text())
allowed={r['package']:r['adapter'] for r in rows if r['status']=='built'}
host='127.0.0.1:18861'
token=secrets.token_urlsafe(24)
logs=[]
def output(*args):
    return subprocess.run(args,capture_output=True,text=True,timeout=15).stdout.strip()

def versions(pkg):
    return list(dict.fromkeys(l.split('|')[1].strip() for l in output('/usr/bin/apt-cache','madison',pkg).splitlines() if '|' in l))

def current(pkg):
    info=output('/usr/bin/dpkg-query','-W','-f=${Status} ${Version}',pkg)
    return info.split()[-1] if info.startswith('install ok installed ') else ''

def transaction(request):
    name=request['package']
    if name not in allowed: raise ValueError('Unknown package')
    if request['action']=='remove':
        if not current(name): raise ValueError('Not installed')
        args=['remove',name]
    elif request['action']=='install' and request['version'] in versions(name):
        args=['--allow-downgrades','install',name+'='+request['version']]
    else: raise ValueError('Unavailable version or action')
    cmd=['/usr/bin/apt-get','--no-install-recommends',*args]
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
            if not 0<n<=512: raise ValueError()
            data=self.rfile.read(n)
            req=json.loads(data)
            if req['action']!='list':
                client.send(data)
                logs.append(client.recv(16384).decode())
            state={p:dict(installed=current(p),versions=versions(p)) for p in allowed}
            self.send(json.dumps(dict(rows=rows,recommended=recommended,state=state,logs=logs[-10:],irq=probe('irq'),disk=probe('disk'))).encode())
        except (ValueError,TypeError,KeyError,subprocess.SubprocessError): self.send_error(400)

if __name__=='__main__':
    os.environ.clear()
    os.environ.update(PATH='/usr/sbin:/usr/bin:/sbin:/bin',LC_ALL='C',DEBIAN_FRONTEND='noninteractive')
    os.chdir('/')
    server,client=socket.socketpair(type=socket.SOCK_SEQPACKET)
    httpd=http.server.HTTPServer(('127.0.0.1',18861),Store)
    print('http://'+host+'  Session key (15 minutes):',token,flush=True)
    if os.fork():
        client.close()
        httpd.server_close()
        while data:=server.recv(513):
            try: answer=transaction(json.loads(data))
            except Exception as e: answer='Refused: '+str(e)
            server.send(answer.encode()[:16000])
        os.wait()
    else:
        server.close()
        if os.getuid()==0:
            os.setgroups([])
            os.setgid(65534)
            os.setuid(65534)
        httpd.timeout=2
        end=time.monotonic()+900
        while time.monotonic()<end: httpd.handle_request()
