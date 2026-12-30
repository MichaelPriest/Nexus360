import hashlib
import json
import struct
import tempfile
import unittest
import zlib
from pathlib import Path
from core.store.artwork import ArtworkRegistry, png_dimensions
from core.store.discovery_registry import DiscoveryRegistry

def png(w=1,h=1):
    def chunk(name, data):
        return struct.pack(">I",len(data))+name+data+struct.pack(">I",zlib.crc32(name+data))
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(b"\0"+b"\x00\x11\x22"*w)*h)+chunk(b"IEND",b"")

class StoreArtworkTest(unittest.TestCase):
    def test_known_identity_only(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            manifest=root/"catalog.json"
            manifest.write_text(json.dumps({"version":1,"provider_id":"demo","items":[{"item_id":"one","title":"Fixture","kind":"homebrew","state":"unverified"}]}))
            folder=root/"demo";folder.mkdir()
            raw=png()
            (folder/"one.png").write_bytes(raw)
            (folder/"unknown.png").write_bytes(raw)
            a=ArtworkRegistry(root,DiscoveryRegistry([manifest]))
            result=a.read("demo","one")
            self.assertEqual(bytes.fromhex(result["data_hex"]),raw)
            self.assertEqual(result["sha256"],hashlib.sha256(raw).hexdigest())
            self.assertIsNone(a.read("demo","unknown"))
            for provider,item in (("..","one"),("demo","../one"),("demo","one.png")):
                with self.assertRaises(ValueError):a.read(provider,item)
            (folder/"one.png").unlink()
            (folder/"one.png").symlink_to(folder/"unknown.png")
            self.assertIsNone(a.read("demo","one"))

    def test_size_dimensions_and_magic(self):
        self.assertEqual(png_dimensions(png()),(1,1))
        for raw in (b"bad",png(321,1),png(1,441),png()+b"x"*100000):
            with self.assertRaises(ValueError):png_dimensions(raw)

if __name__=="__main__":unittest.main()
