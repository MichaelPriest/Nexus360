import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest

spec=importlib.util.spec_from_file_location("verify_package",Path(__file__).resolve().parents[1]/"xbox360/installer/verify_package.py")
package=importlib.util.module_from_spec(spec);spec.loader.exec_module(package)

class PackageReview(unittest.TestCase):
    def test_matching_digest_never_approves_installation(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"NexusConnect.xex"
            raw=b"XEX2"+b"fake fixture only"
            p.write_bytes(raw);expected=hashlib.sha256(raw).hexdigest()
            result=package.inspect(p,expected)
            self.assertTrue(result["digest_matches"])
            for key in ("signature_verified","hardware_verified","approved_for_install","installed"):
                self.assertFalse(result[key])
            self.assertEqual(p.read_bytes(),raw)
            with self.assertRaises(ValueError):package.inspect(p,"0"*64)
            p.write_bytes(b"FAKE"+raw)
            with self.assertRaises(ValueError):package.inspect(p,hashlib.sha256(p.read_bytes()).hexdigest())
    def test_diagnostic_and_symbolic_link_refused(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);p=root/"NexusLab.xex";p.write_bytes(b"XEX2fixture")
            sha=hashlib.sha256(p.read_bytes()).hexdigest()
            with self.assertRaises(ValueError):package.inspect(p,sha)
            (root/"NexusConnect.xex").symlink_to(p)
            with self.assertRaises(ValueError):package.inspect(root/"NexusConnect.xex",sha)
