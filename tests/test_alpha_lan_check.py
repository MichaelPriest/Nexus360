import argparse
import json
import pathlib
import socket
import sys
import threading
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import alpha_lan_check as lan


class LanCheck(unittest.TestCase):
    def test_targets(self):
        for ip in ("192.168.1.10", "10.0.0.2", "172.31.1.1", "169.254.1.1"):
            self.assertEqual(lan.target_ip(ip), ip)
        for ip in ("8.8.8.8", "127.0.0.1", "localhost", "255.255.255.255",
                   "192.168.1.255", "192.168.1.0", "169.254.0.2", "169.254.255.2", "172.32.0.1", "::1"):
            with self.assertRaises(argparse.ArgumentTypeError):
                lan.target_ip(ip)

    def test_exact_contract(self):
        reply = json.dumps(lan.EXPECTED).encode()
        self.assertTrue(lan.valid_reply(reply))
        for invalid in (b"", b"\xff", b"[" * 512, reply + b" " * 512,
                        reply.replace(b'false', b'0'), reply.replace(b'1,', b'true,', 1),
                        reply.replace(b'"port": 0', b'"port": 1, "port": 0'),
                        json.dumps(lan.EXPECTED | {"extra": True}).encode()):
            self.assertFalse(lan.valid_reply(invalid), invalid[:50])

    def test_actual_udp(self):
        # Loopback is available only to the test, never accepted by the CLI.
        for reply, expected in ((json.dumps(lan.EXPECTED).encode(), "valid-probe"),
                                (b"bad", "invalid-reply"), (None, "no-reply")):
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as server:
                server.bind(("127.0.0.1", 0))
                server.settimeout(1)
                received = []
                def serve():
                    packet, addr = server.recvfrom(512)
                    received.append(packet)
                    if reply is not None:
                        server.sendto(reply, addr)
                thread = threading.Thread(target=serve)
                thread.start()
                result = lan.sample("127.0.0.1", timeout=.25, port=server.getsockname()[1])
                thread.join(2)
                self.assertEqual(received, [lan.REQUEST])
                self.assertEqual(result["state"], expected)


if __name__ == "__main__":
    unittest.main()
