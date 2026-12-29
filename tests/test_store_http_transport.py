import tempfile
import unittest
from unittest.mock import patch
from core.store.staging import Staging
from core.store.http_transport import download

class TransportTests(unittest.TestCase):
    def test_reject_sources(self):
        with tempfile.TemporaryDirectory() as root:
            with patch("core.store.http_transport.http.client.HTTPSConnection") as conn:
                for url in ("http://example.org/a", "https://other.org/a", "https://user@example.org/a", "https://example.org:444/a"):
                    with self.assertRaises(ValueError):
                        download(Staging(root), "job", url, {"example.org"}, 10)
                conn.assert_not_called()
