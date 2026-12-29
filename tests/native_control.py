"""Exercise the real Noble ARM64 irqbalance daemon, not a mock, on disposable CI."""
import json,os,subprocess,sys
from pathlib import Path
assert os.geteuid()==0 and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted'
sys.path.insert(0,'/usr/lib/axion')
from control import NativeIRQ,Transaction
b=NativeIRQ();t=Transaction(b);b.prepare();before=b.snapshot();s=t.do('status')['settings']
assert not t.journal.exists() and before['config'] is None
try:
    s.update(enabled=True,interval=11,deepestcache=2,debug=False,banned_cpulist=[],banirq=[])
    after=t.do('apply',s);assert after['active'] and after['settings']==s
    p=subprocess.check_output(['systemctl','show','-p','MainPID','--value','irqbalance.service'],text=True).strip()
    assert int(p)>0
    args=Path('/proc',p,'cmdline').read_bytes().split(b'\0');assert b'--interval=11' in args,args
    t.do('rollback');assert b.snapshot()==before
    s['enabled']=False;after=t.do('apply',s);assert not after['active'] and not after['settings']['enabled']
    t.do('rollback');assert b.snapshot()==before
    try:t.do('apply',{**s,'interval':0})
    except ValueError:pass
    else:raise AssertionError('Invalid input accepted')
    assert b.snapshot()==before
    # Exercise multiple writes then release control back to the native vendor unit.
    s['enabled']=before['enabled'];t.do('apply',s)
    s['interval']=12;t.do('apply',s);result=t.do('restore-native');assert not result['managed']
    assert b.snapshot()['config'] is None
    # Restore original active and enablement state for this disposable test.
    b.apply(before);t.journal.unlink()
    print(json.dumps({'package':'axion-luci-app-irqbalance','real_native_service':True,'native_process_args':True,'enable_disable':True,'rollback':True,'restore_native_defaults':True,'invalid_input_refused':True,'physical_hardware':False}))
finally:
    if t.journal.exists():t.do('rollback')
