"""Compile the same probe protocol/socket code on Linux and exercise real UDP."""
import json
import pathlib
import shutil
import socket
import subprocess
import tempfile
import unittest

ROOT=pathlib.Path(__file__).resolve().parents[1]
@unittest.skipUnless(shutil.which("g++"), "host g++ required")
class NativeProbe(unittest.TestCase):
    def test_udp_probe_never_advertises_pairing(self):
        with tempfile.TemporaryDirectory() as d:
            exe=pathlib.Path(d)/"probe"
            subprocess.run(["g++","-std=c++03","-Wall","-Wextra","-Werror",str(ROOT/"xbox360/plugin/probe_host.cpp"),"-o",str(exe)],check=True)
            for bad in ("127.1","localhost","127.0.0.256","127.0.0.1.","255.255.255.255","127.0.0.-1","127.0.0.0000",""):
                invalid=subprocess.run([str(exe),bad,"47361"],capture_output=True,timeout=2)
                self.assertEqual(invalid.returncode,3,bad)
            with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as reserve:
                reserve.bind(("127.0.0.1",0));port=reserve.getsockname()[1]
            proc=subprocess.Popen([str(exe),"127.0.0.1",str(port)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            try:
                self.assertIn("diagnostic only",proc.stdout.readline())
                with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as client:
                    client.settimeout(.3)
                    client.sendto(b"invalid",("127.0.0.1",port))
                    with self.assertRaises(TimeoutError):client.recvfrom(512)
                    client.sendto(b"NEXUS360_DISCOVER_V1",("127.0.0.1",port))
                    reply,addr=client.recvfrom(512)
                    self.assertEqual(addr[1],port)
                    self.assertEqual(json.loads(reply),{"protocol":1,"name":"Nexus360 Native Probe","mode":"native-probe","port":0,"pairing":False})
            finally:
                proc.terminate()
                _,err=proc.communicate(timeout=5)
                self.assertEqual(proc.returncode,0,err)
