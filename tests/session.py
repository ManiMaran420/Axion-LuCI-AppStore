import urllib.request as web, urllib.error, json,subprocess,os,signal
p=subprocess.Popen(['sudo','axion-appstore'],stdout=subprocess.PIPE,text=True,start_new_session=True)
try:
    key=p.stdout.readline().split()[-1]
    url='http://127.0.0.1:18861'
    assert b'App Store' in web.urlopen(url).read()
    def call(action='list',token=key,**kw):
        req=web.Request(url+'/api',json.dumps(dict(action=action,**kw)).encode(),{'Authorization':token,'Origin':url})
        return json.load(web.urlopen(req,timeout=60))
    try: call(token='invalid')
    except urllib.error.HTTPError as e: assert e.code==403
    else: raise AssertionError()
    name='axion-luci-app-hd-idle'
    v=call()['state'][name]['versions'][0]
    assert call('remove',package='apt')['logs'][-1].startswith('Refused')
    r=call('install',package=name,version=v)
    assert r['state'][name]['installed']==v,r['logs']
    assert b'function disk' in web.urlopen(url+'/disk.js').read()
    observer='axion-luci-proto-modemmanager-observer'
    version=call()['state'][observer]['versions'][0]
    assert call('install',package=observer,version=version)['state'][observer]['installed']==version
    r=call('inspect',package=observer)
    assert 'modem' in r['observations'] and 'ModemManager.service' in r['services']
    p_name='axion-luci-app-irqbalance'
    assert not call('control',package='apt',operation='status')['ok']
    info=call('control',package=p_name,operation='status');assert info['ok'],info
    s=info['result']['settings'];s['interval']=0
    assert not call('control',package=p_name,operation='apply',settings=s)['ok']
    from browser import exercise
    exercise(url,key)
    assert not call('remove',package=observer)['state'][observer]['installed']
    try:call('inspect',package=observer)
    except urllib.error.HTTPError as e:assert e.code==400
    else:raise AssertionError('uninstalled observer accessible')
    assert not call('remove',package=name)['state'][name]['installed']
finally:
    subprocess.run(['sudo','kill','-TERM','--','-'+str(p.pid)],check=False)
