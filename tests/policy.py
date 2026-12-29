import unittest
from adapters.service import unit
from compat.hardware import check,release

class Policy(unittest.TestCase):
    def test_unknown_module(self):
        self.assertFalse(check(['kmod-unknown'],release())['kmod-unknown'])
    def test_foreground(self):
        stanza='procd_open_instance\nprocd_set_param command /bin/read --stat\nprocd_close_instance'
        rule={'/bin/read':('/usr/lib/axion/read',['--stat'])}
        self.assertIn('PrivateNetwork=yes',unit(stanza,rule))
        for bad in [stanza+'\nreboot',stanza.replace('--stat','--write'),stanza.replace('/bin/read','/bin/sh')]:
            with self.assertRaises(ValueError):unit(bad,rule)
if __name__=='__main__':unittest.main()
