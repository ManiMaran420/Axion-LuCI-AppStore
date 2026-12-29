import json,tempfile,unittest,sys
from pathlib import Path
from unittest.mock import patch
from compat import observer
import csv
from actf import contracts,preflight,trace_observers

class ACTF(unittest.TestCase):
    def test_static_read_write_rpc(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);app=root/'a/b/app';app.mkdir(parents=True)
            (app/'test.js').write_text("fs.read('/proc/interrupts'); fs.write('/etc/config/test',v); rpc.declare({object:'test',method:'set'}); poll.add(f);")
            result=contracts.details({'repo':'a/b','path':'app'},root)
            self.assertEqual(result['literal_paths'],['/etc/config/test','/proc/interrupts'])
            self.assertEqual(set(result['operation_candidates']),{'read','write','declare','add'})
            self.assertEqual(result['rpc_labels'],['set','test'])
            self.assertEqual(contracts.details({'repo':'a/b','path':'../..'},root)['scanned'],0)
    def test_kernel_config_and_module(self):
        with patch.object(preflight,'config',return_value='CONFIG_TUN=m\nCONFIG_NET_SCHED=y\n'):
            k=preflight.Kernel('fixture')
        with patch.object(k,'module',return_value='exact-kernel-module'):
            self.assertEqual(k.capability('tun',{'config':['CONFIG_TUN'],'modules':['tun']})['status'],'available-evidence')
        self.assertEqual(k.capability('unknown',None)['status'],'unmapped')
        self.assertEqual(k.capability('sched',{'config':['CONFIG_NET_SCHED'],'modules':[]})['status'],'available-evidence')
    def test_trace(self):
        s=trace_observers.summarize(['123 openat(AT_FDCWD, "/proc/stat", O_RDONLY) = 3','123 openat(AT_FDCWD, "/sys/test", O_WRONLY) = -1','123 execve("/bin/test", [], []) = 0'])
        self.assertEqual(s['read_open_attempts'],1);self.assertEqual(s['protected_write_attempts'],1)
        self.assertEqual(s['executions'],1)
    def test_observer_profiles(self):
        rows=list(csv.DictReader(Path('manifests/native-observers.tsv').read_text().splitlines(),delimiter='\t'))
        self.assertGreaterEqual(len(rows),119)
        self.assertEqual(len(rows),len({r['name'] for r in rows}))
        for r in rows:
            self.assertTrue(all(observer.VALID.fullmatch(x) for x in r['packages'].split(',') if x),r)
            self.assertTrue(all(observer.UNIT.fullmatch(x) for x in r['units'].split(',') if x),r)
            self.assertTrue(all(x in observer.PROBES for x in r['probes'].split(',') if x),r)
    def test_observer_evidence_redacted(self):
        pkg='axion-luci-app-test-observer'
        contracts=[{'scope':'native-observer','package':pkg}]
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/(pkg+'.json')).write_text(json.dumps({'packages':[],'units':[],'probes':['modem']}))
            with patch.dict(observer.PROBES,{'modem':lambda:{'secret':'never include raw values'}}):
                evidence=preflight.observer_health({pkg:'1.0'},contracts,root)
            self.assertEqual(evidence[pkg]['probe_checks'],{'modem':'readable'})
            self.assertNotIn('secret',json.dumps(evidence))
            self.assertEqual(preflight.observer_health({pkg:'1.0'},contracts,root,budget=0)[pkg]['status'],'budget-exhausted')
    def test_probe_cache(self):
        calls=[]
        with patch.dict(observer.PROBES,{'modem':lambda:calls.append(1) or {'ok':True}}):
            cache={};profile={'packages':[],'units':[],'probes':['modem']}
            observer.observe(profile,cache);observer.observe(profile,cache)
        self.assertEqual(len(calls),1)
    def test_fixture_write_rollback(self):
        # Exercise fixture backup, state change, readback and rollback. This is not a real application control test.
        with tempfile.TemporaryDirectory() as tmp:
            state=Path(tmp)/'uci-fixture.json'
            state.write_text('{"enabled":false}')
            previous=state.read_bytes()
            try:
                state.write_text('{"enabled":true}')
                self.assertTrue(json.loads(state.read_text())['enabled'])
            finally:state.write_bytes(previous)
            self.assertFalse(json.loads(state.read_text())['enabled'])
if __name__=='__main__':unittest.main()
