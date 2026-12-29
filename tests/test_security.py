import unittest,tarfile
from security.check import member_name,paths
from security.inventory import closure
from security.gate import assess
from appstore.apt_sources import approved_config,expected,apt_options


def package(name,depends='',provides='',arch='arm64'):
    return f'Package: {name}\nStatus: install ok installed\nArchitecture: {arch}\nVersion: 1.0\nDepends: {depends}\nProvides: {provides}\n'

class Security(unittest.TestCase):
    def test_exact_package_paths(self):
        expected=paths('axion-luci-app-example-observer')
        self.assertIn('usr/lib/axion/observers/axion-luci-app-example-observer.json',expected)
        self.assertNotIn('usr/bin/sh',expected)
        for name in ('/boot/dtb','../etc/shadow','usr/bin/../../etc/shadow'):
            with self.assertRaises(ValueError):member_name(tarfile.TarInfo(name))
        member=tarfile.TarInfo('usr/lib/axion/observer.py');member.type=tarfile.SYMTYPE
        with self.assertRaises(ValueError):member_name(member)

    def test_explicit_apt_sources(self):
        source=''.join(f'{k}: {v}\n' for k,v in expected('offline').items())
        self.assertTrue(approved_config('offline',source,'sources'))
        self.assertFalse(approved_config('offline',source+'Trusted: yes\n','sources'))
        self.assertFalse(approved_config('offline',source.replace('/usr/share/axion/prebuilt','/tmp/untrusted'),'sources'))
        self.assertFalse(approved_config('offline',source.replace('axion-offline.gpg','untrusted.gpg'),'sources'))
        self.assertIn('APT::Get::AllowUnauthenticated=false',apt_options('/tmp/test'))
        self.assertIn('Dir::Etc::sourcelist=/dev/null',apt_options('/tmp/test'))

    def test_dependency_inventory(self):
        db='\n'.join([package('axion-appstore','python3, virtual-apt | alternate'),package('python3','libc6:any'),package('apt','libc6',provides='virtual-apt (= 1.0)'),package('libc6'),package('unrelated')])
        _,rows=closure(db,['axion-appstore']);self.assertEqual({r['name'] for r in rows},{'axion-appstore','python3','apt','libc6'})
        with self.assertRaises(ValueError):closure(db,['missing'])
        with self.assertRaises(ValueError):closure(package('axion-appstore','unknown'),['axion-appstore'])
    def test_scan_gate(self):
        inv={'scope':'fixture','packages':[{'name':'axion-appstore'},{'name':'python3'}]}
        r={'Metadata':{'OS':{'Family':'ubuntu','Name':'24.04'}},'Results':[{'Class':'os-pkgs','Type':'ubuntu','Packages':[{'Name':'python3'}]}]}
        self.assertEqual(assess(r,inv)['status'],'passed')
        r['Results'][0]['Vulnerabilities']=[{'PkgName':'python3','Severity':'CRITICAL','VulnerabilityID':'fixture'}]
        self.assertEqual(assess(r,inv)['status'],'blocked')
        r['Results'][0]['Vulnerabilities'][0]['Severity']='HIGH'
        self.assertEqual(assess(r,inv)['status'],'blocked')
        r['Results'][0]['Packages']=[]
        with self.assertRaises(ValueError):assess(r,inv)
        with self.assertRaises(ValueError):assess({},inv)
if __name__=='__main__':unittest.main()
