import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from compat.control import validate,render,parse,Transaction,dispatch

BASE=dict(enabled=True,deepestcache=2,interval=10,banned_cpulist=[1],banirq=[31],debug=False)
class FakeNative:
    def __init__(self,state):
        self.state=state;self.current=dict(config=None,enabled=False,active=False);self.fail=False
    def prepare(self):pass
    def facts(self):return [0,1],[31,32]
    def snapshot(self):return dict(self.current)
    def status(self):return self.snapshot()
    def apply(self,target):
        self.current=dict(target)
        if self.fail:self.fail=False;raise ValueError('native start failed')

class ControlTests(unittest.TestCase):
    def test_strict_settings(self):
        self.assertEqual(parse(render(validate(BASE,[0,1],[31,32]))),BASE)
        for field,value in [('interval',True),('interval',0),('deepestcache','2;sh'),('enabled',1),('banirq',[99]),('banned_cpulist',[0,1]),('debug','true'),('banirq',[31,31])]:
            with self.assertRaises(ValueError):validate({**BASE,field:value},[0,1],[31,32])
        with self.assertRaises(ValueError):parse(render(BASE)+'ExecStart=/bin/sh\n')
        with self.assertRaises(ValueError):dispatch(dict(action='control',package='apt',operation='status'))
    def test_transaction_and_rollback(self):
        with tempfile.TemporaryDirectory() as d,patch('compat.control.read_owned',side_effect=lambda p:p.read_text() if p.exists() else None):
            b=FakeNative(Path(d));t=Transaction(b);before=b.snapshot()
            self.assertTrue(t.do('apply',BASE)['active']);self.assertTrue(t.do('status')['rollback_available'])
            t.do('rollback');self.assertEqual(b.snapshot(),before)
            b.fail=True
            with self.assertRaisesRegex(ValueError,'prior configuration restored'):t.do('apply',BASE)
            self.assertEqual(b.snapshot(),before);self.assertFalse(t.journal.exists())
            t.do('apply',BASE);b.current['active']=False
            with self.assertRaisesRegex(ValueError,'External changes'):t.do('rollback')
            record=json.loads(t.journal.read_text());record['pending']=True;t.journal.write_text(json.dumps(record))
            with self.assertRaisesRegex(ValueError,'Interrupted'):t.do('apply',BASE)
            t.do('rollback');self.assertEqual(b.snapshot(),before)
            t.do('apply',BASE);t.do('apply',{**BASE,'interval':15});t.do('restore-native')
            self.assertIsNone(b.snapshot()['config']);self.assertTrue(b.snapshot()['active'])
            t.do('rollback');self.assertEqual(parse(b.snapshot()['config'])['interval'],15)
if __name__=='__main__':unittest.main()
