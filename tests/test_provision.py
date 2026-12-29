import importlib.util
import pathlib
import tempfile
import unittest
import hashlib
import ssl
import shutil
import os
ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("nexus_provision",ROOT/"xbox360/xsdk-lab/provision.py")
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
@unittest.skipUnless(shutil.which("openssl"),"OpenSSL required")
class Provision(unittest.TestCase):
    def test_unique_bundle_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            pin,code=module.provision(root/"first")
            pin2,code2=module.provision(root/"second")
            raw=(root/"first"/"nexus-seed.bin").read_bytes()
            self.assertEqual(len(raw),48)
            self.assertEqual(raw[32:].hex(),code)
            self.assertNotEqual(code,code2);self.assertNotEqual(pin,pin2)
            cert=(root/"first"/"nexus-cert.pem").read_text()
            self.assertEqual(hashlib.sha256(ssl.PEM_cert_to_DER_cert(cert)).hexdigest(),pin)
            if os.name=="posix":
                self.assertEqual((root/"first"/"nexus-key.pem").stat().st_mode&0o777,0o600)
                self.assertEqual((root/"first"/"nexus-seed.bin").stat().st_mode&0o777,0o600)
            with self.assertRaises(FileExistsError):module.provision(root/"first")
            self.assertEqual((root/"first"/"nexus-seed.bin").read_bytes(),raw)
