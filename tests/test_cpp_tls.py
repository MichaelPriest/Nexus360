"""Integration of actual C++ session/HTTP code with OpenSSL TLS on Linux."""
import hashlib
import http.client
import json
import pathlib
import shutil
import socket
import ssl
import subprocess
import tempfile
import time
import unittest

ROOT=pathlib.Path(__file__).resolve().parents[1]
@unittest.skipUnless(shutil.which("g++") and shutil.which("openssl") and shutil.which("pkg-config"),"C++ OpenSSL host required")
class CppTLS(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        root=pathlib.Path(cls.temp.name)
        cls.exe=root/"nexus-tls";cls.cert=root/"cert.pem";cls.key=root/"key.pem"
        flags=subprocess.check_output(["pkg-config","--cflags","--libs","openssl"],text=True).split()
        subprocess.run(["g++","-std=c++03","-Wall","-Wextra","-Werror",str(ROOT/"core/native_host/server.cpp"),"-o",str(cls.exe),*flags],check=True)
        subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","1","-subj","/CN=Nexus test","-keyout",str(cls.key),"-out",str(cls.cert)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        cls.fingerprint=hashlib.sha256(ssl.PEM_cert_to_DER_cert(cls.cert.read_text())).hexdigest()
    def setUp(self):
        with socket.socket() as s:s.bind(("127.0.0.1",0));self.port=s.getsockname()[1]
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:s.bind(("127.0.0.1",0));self.udp_port=s.getsockname()[1]
        self.proc=subprocess.Popen([str(self.exe),"127.0.0.1",str(self.port),str(self.cert),str(self.key),str(self.udp_port)],text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        self.addCleanup(self.stop)
        self.assertEqual(self.proc.stdout.readline().strip(),"TLS SHA256: "+self.fingerprint)
        self.code=self.proc.stdout.readline().strip().split(": ",1)[1]
        self.assertIn("cpp-host",self.proc.stdout.readline())
    def stop(self):
        self.proc.terminate()
        _,err=self.proc.communicate(timeout=7)
        self.assertEqual(self.proc.returncode,0,err)
    def connect(self,pin=None):
        c=http.client.HTTPSConnection("127.0.0.1",self.port,context=ssl._create_unverified_context(),timeout=5)
        c.connect()
        if hashlib.sha256(c.sock.getpeercert(binary_form=True)).hexdigest()!=(pin or self.fingerprint):
            c.close();raise ValueError("pin mismatch")
        return c
    def request(self,method,path,body=None,token=None):
        c=self.connect()
        try:
            headers={"Content-Type":"application/json"}
            if token:headers["Authorization"]="Bearer "+token
            c.request(method,path,json.dumps(body) if body is not None else None,headers)
            response=c.getresponse();return response.status,json.loads(response.read())
        finally:c.close()
    def pair(self):
        status,result=self.request("POST","/v1/pair",{"code":self.code})
        self.assertEqual(status,200);self.assertEqual(len(result["token"]),64)
        return result["token"]
    def test_discovery_announces_only_host_service(self):
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
            s.settimeout(2)
            s.sendto(b"NEXUS360_DISCOVER_V1",("127.0.0.1",self.udp_port))
            data,addr=s.recvfrom(512)
            self.assertEqual(addr[1],self.udp_port)
            self.assertEqual(json.loads(data),{"protocol":1,"name":"Nexus360 C++ Lab","mode":"cpp-host","port":self.port,"pairing":True})
        self.pair()
        time.sleep(.25)  # Respect the global 5/s probe rate limit.
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
            s.settimeout(2)
            s.sendto(b"NEXUS360_DISCOVER_V1",("127.0.0.1",self.udp_port))
            data,_=s.recvfrom(512)
            self.assertFalse(json.loads(data)["pairing"])
    def test_pin_pair_read_only_logout(self):
        with self.assertRaises(ValueError):self.connect("0"*64)
        self.assertEqual(self.request("GET","/v1/status")[0],401)
        token=self.pair()
        status,data=self.request("GET","/v1/status",token=token)
        self.assertEqual(status,200)
        self.assertEqual(data["mode"],"cpp-host")
        self.assertFalse(data["hardware_verified"])
        self.assertEqual(data["capabilities"],["status","logout"])
        self.assertEqual(self.request("POST","/v1/input",{"button":"a"},token)[0],501)
        self.assertEqual(self.request("GET","/v1/files",token=token)[0],501)
        self.assertEqual(self.request("POST","/v1/logout",{},token)[0],200)
        self.assertEqual(self.request("GET","/v1/status",token=token)[0],401)
        self.assertEqual(self.request("POST","/v1/pair",{"code":self.code})[0],403)
    def test_five_bad_codes(self):
        for _ in range(5):self.assertEqual(self.request("POST","/v1/pair",{"code":"bad"})[0],403)
        self.assertEqual(self.request("POST","/v1/pair",{"code":self.code})[0],403)
    def test_plaintext_not_accepted(self):
        with socket.create_connection(("127.0.0.1",self.port),timeout=2) as s:
            s.sendall(b"GET /v1/status HTTP/1.1\r\nHost: localhost\r\n\r\n")
            try:self.assertNotIn(b"HTTP/1.1 200",s.recv(1024))
            except ConnectionResetError:pass
        self.pair()
    def test_duplicate_header_and_chunking_rejected(self):
        for headers in (b"Content-Length: 2\r\nContent-Length: 2\r\n",b"Transfer-Encoding: chunked\r\n"):
            conn=self.connect()
            try:
                conn.sock.sendall(b"POST /v1/pair HTTP/1.1\r\nHost: localhost\r\nContent-Type: application/json\r\n"+headers+b"\r\n{}")
                self.assertIn(b"400 Bad Request",conn.sock.recv(1024))
            finally:conn.close()
        self.pair()
