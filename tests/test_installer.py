import pathlib
import subprocess
import sys
import tempfile
import unittest
from xbox360.installer.plan_launch_ini import plan,PLUGIN_PATH
class Installer(unittest.TestCase):
    def test_preserves_other_sections_and_comment(self):
        raw=b"[Paths]\r\ndefault = Hdd:\\Aurora.xex\r\n[Plugins]\r\nplugin1 = Hdd:\\existing.xex\r\nplugin2 = ;free\r\n[Settings]\r\nfoo=true\r\n"
        new,slot,status=plan(raw)
        self.assertEqual((slot,status),(2,"planned"))
        self.assertEqual(new,raw.replace(b"plugin2 = ;free",("plugin2 = "+PLUGIN_PATH+" ;free").encode()))
    def test_full_and_duplicate_fail_closed(self):
        raw=("[Plugins]\n"+"".join(f"plugin{i} = Hdd:\\p{i}.xex\n" for i in range(1,6))).encode()
        with self.assertRaises(ValueError):plan(raw)
        with self.assertRaises(ValueError):plan(b"[Plugins]\nplugin1=\nplugin1=\n")
        with self.assertRaises(ValueError):plan(b"[Plugins]\n[Plugins]\n")
        with self.assertRaises(ValueError):plan(b"[Plugins]\nplugin1 malformed\n")
    def test_absent_section_and_idempotency(self):
        raw=b"[Settings]\nfoo=bar"
        new,slot,status=plan(raw)
        self.assertEqual(new,raw+b"\n[Plugins]\n"+("plugin1 = "+PLUGIN_PATH+"\n").encode())
        self.assertEqual(plan(new),(new,slot,"already_present"))
    def test_different_existing_nexus_and_traversal(self):
        with self.assertRaises(ValueError):plan(b"[Plugins]\nplugin1=Usb:\\Other\\NexusConnect.xex\n")
        with self.assertRaises(ValueError):plan(b"",r"Hdd:\..\NexusConnect.xex")
    def test_cli_refuses_overwrite_source(self):
        script=pathlib.Path(__file__).resolve().parents[1]/"xbox360/installer/plan_launch_ini.py"
        with tempfile.TemporaryDirectory() as d:
            src=pathlib.Path(d)/"launch.ini";src.write_bytes(b"[Plugins]\n")
            result=subprocess.run([sys.executable,str(script),str(src),"--output",str(src)],capture_output=True)
            self.assertNotEqual(result.returncode,0)
            self.assertEqual(src.read_bytes(),b"[Plugins]\n")
