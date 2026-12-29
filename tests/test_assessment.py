import os,sys,unittest
from unittest.mock import patch
sys.path.insert(0,'converter')
from assessment import classify,unique
from compat import observer

class Checks(unittest.TestCase):
    def test_dependency_classes(self):
        self.assertEqual(classify('+kmod-tun')['kind'],'armbian-driver-review')
        self.assertIsNone(classify('+kmod-tun')['candidate'])
        self.assertEqual(classify('+firewall4')['kind'],'native-adapter')
        self.assertEqual(classify('+PACKAGE_FOO:mdadm')['candidate'],'mdadm')
        self.assertTrue(classify('+PACKAGE_FOO:mdadm')['conditional'])
        self.assertEqual(classify('@TARGET_x86')['kind'],'build-condition')
        self.assertEqual(classify('+luci-base')['kind'],'compatibility-adapter')
    def test_modem_privacy(self):
        with patch.object(observer,'run',side_effect=[
          '{"modem-list":["/org/freedesktop/ModemManager1/Modem/0","/bad/path"]}',
          '{"modem":{"generic":{"manufacturer":"Quectel","model":"RM520N-GL","state":"registered","equipment-identifier":"secret","own-numbers":["secret"]},"3gpp":{"operator-name":"Example","imei":"secret"}}}'
        ]):
            result=observer.modems()
        self.assertEqual(result['readable'][0]['model'],'RM520N-GL')
        self.assertNotIn('secret',str(result))
    def test_allowlist(self):
        for profile in (dict(packages=['--help'],units=[],probes=[]),dict(packages=[],units=['../../x.service'],probes=[]),dict(packages=[],units=[],probes=[' arbitrary'])):
            with self.assertRaises(ValueError):observer.observe(profile)
if __name__=='__main__':unittest.main()
