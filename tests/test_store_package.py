import tempfile
import unittest
from pathlib import Path
from core.store.package import identify_package

class PackageTests(unittest.TestCase):
    def test_signatures(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"misleading.iso"
            for header,kind in [(b"XEX2","xex"),(b"XBEH","xbe"),(b"CON ","con"),(b"LIVE","live"),(b"PIRS","pirs"),(b"PK\x03\x04","zip"),(b"XEX","unknown"),(b"","unknown")]:
                p.write_bytes(header)
                self.assertEqual(identify_package(p),kind)
