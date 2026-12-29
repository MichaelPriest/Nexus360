"""Integration of actual C++ session/HTTP code with OpenSSL TLS on Linux."""
import hashlib
import http.client
import json
import os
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
        self.addCleanup(self.stop)
        self.start()
    def start(self,catalog=None,share=None,offers=(),inbox=None):
        cmd=[str(self.exe),"127.0.0.1",str(self.port),str(self.cert),str(self.key),str(self.udp_port)]
        if catalog is not None:cmd.append(str(catalog))
        if share is not None:cmd.extend(["--share",str(share)])
        for offer in offers:cmd.extend(["--offer",str(offer)])
        if inbox is not None:cmd.extend(["--inbox",str(inbox)])
        self.proc=subprocess.Popen(cmd,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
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
        self.assertEqual(self.request("GET","/v1/downloads",token=token)[0],501)
        self.assertEqual(self.request("POST","/v1/uploads/start",{"manifest":"0"*64+"-1"},token)[0],404)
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

    def test_catalog_read_only(self):
        self.stop()
        with socket.socket() as sock:sock.bind(("127.0.0.1",0));self.port=sock.getsockname()[1]
        with tempfile.TemporaryDirectory() as td:
            manifest=pathlib.Path(td)/"catalog.tsv"
            manifest.write_text('NEXUS-CATALOG-1\ngame\tABCDEF01\tJogo "Teste"\ndashboard\tlocal-dash\tPainel próprio\nplugin\tlocal-addon\tExtensão local\n',encoding="utf-8")
            self.start(manifest)
            for endpoint in ("library","dashboards","plugins"):
                self.assertEqual(self.request("GET","/v1/"+endpoint)[0],401)
            token=self.pair()
            _,status=self.request("GET","/v1/status",token=token)
            self.assertEqual(status["capabilities"],["status","logout","library","dashboards","plugins"])
            for endpoint,expected in (("library",{"id":"ABCDEF01","name":'Jogo "Teste"'}),("dashboards",{"id":"local-dash","name":"Painel próprio"}),("plugins",{"id":"local-addon","name":"Extensão local"})):
                code,result=self.request("GET","/v1/"+endpoint,token=token)
                self.assertEqual(code,200)
                self.assertEqual(result,{"source":"owner_manifest","hardware_verified":False,"items":[expected]})
                self.assertEqual(self.request("POST","/v1/"+endpoint,{},token)[0],404)
            self.assertEqual(self.request("GET","/v1/files",token=token)[0],501)
            self.request("POST","/v1/logout",{},token)
            self.assertEqual(self.request("GET","/v1/library",token=token)[0],401)

    def test_share_real_metadata_and_root_confinement(self):
        self.stop()
        with socket.socket() as sock:sock.bind(("127.0.0.1",0));self.port=sock.getsockname()[1]
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            share=root/"share";share.mkdir()
            (share/"dados.txt").write_bytes(b"12345")
            (share/"pasta").mkdir()
            (share/"pasta"/"inner.txt").write_text("not exposed")
            (share/".hidden").write_text("hidden")
            secret=root/"secret";secret.write_text("private")
            (share/"link").symlink_to(secret)
            os.link(secret,share/"hardlink")
            os.mkfifo(share/"fifo")
            self.start(share=share)
            self.assertEqual(self.request("GET","/v1/files")[0],401)
            token=self.pair()
            _,status=self.request("GET","/v1/status",token=token)
            self.assertIn("files",status["capabilities"])
            code,listing=self.request("GET","/v1/files",token=token)
            self.assertEqual(code,200)
            self.assertEqual(listing,{"source":"local_share","hardware_verified":False,"truncated":False,"items":[{"name":"pasta","kind":"directory","size_bytes":None},{"name":"dados.txt","kind":"file","size_bytes":5}]})
            self.assertEqual(self.request("GET","/v1/files",token=token)[1],listing)
            for path in ("/v1/files/../secret","/v1/files?path=secret","/v1/files/%2e%2e","/v1/files/secret"):
                self.assertIn(self.request("GET",path,token=token)[0],(400,404))
            self.assertEqual(self.request("POST","/v1/files",{},token)[0],404)
            # Replacing the named directory cannot redirect the opened root.
            share.rename(root/"original")
            share.mkdir();(share/"replacement").write_text("no")
            self.assertEqual(self.request("GET","/v1/files",token=token)[1],listing)
            for i in range(150):(root/"original"/("item%03d"%i)).touch()
            _,large=self.request("GET","/v1/files",token=token)
            self.assertTrue(large["truncated"]);self.assertEqual(len(large["items"]),128)
            self.request("POST","/v1/logout",{},token)
            self.assertEqual(self.request("GET","/v1/files",token=token)[0],401)
    def test_share_symlink_root_refused(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td);(root/"target").mkdir();(root/"alias").symlink_to(root/"target")
            result=subprocess.run([str(self.exe),"127.0.0.1","1",str(self.cert),str(self.key),"--share",str(root/"alias")],capture_output=True,text=True,timeout=5)
            self.assertEqual(result.returncode,10)
            self.assertIn("Invalid local share",result.stderr)

    def test_download_explicit_offers(self):
        self.stop()
        with socket.socket() as sock:sock.bind(("127.0.0.1",0));self.port=sock.getsockname()[1]
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td);p=root/"package.txt";content=bytes(range(256))*300
            p.write_bytes(content);empty=root/"empty";empty.touch()
            (root/"private.txt").write_text("not offered")
            self.start(offers=[p,empty])
            self.assertEqual(self.request("GET","/v1/downloads")[0],401)
            self.assertEqual(self.request("GET","/v1/downloads/2/0")[0],401)
            token=self.pair()
            _,status=self.request("GET","/v1/status",token=token)
            self.assertIn("downloads",status["capabilities"])
            code,index=self.request("GET","/v1/downloads",token=token)
            self.assertEqual(code,200);self.assertEqual(index["source"],"local_offers")
            item=next(i for i in index["items"] if i["name"]=="package.txt")
            self.assertEqual(item["sha256"],hashlib.sha256(content).hexdigest())
            self.assertEqual(item["size_bytes"],len(content));self.assertEqual(len(index["items"]),2)
            id=item["id"];received=bytearray()
            for offset in range(0,len(content),32768):
                code,chunk=self.request("GET",f"/v1/downloads/{id}/{offset}",token=token)
                self.assertEqual(code,200);self.assertEqual(chunk["offset"],offset)
                block=bytes.fromhex(chunk["data_hex"]);self.assertLessEqual(len(block),32768);received.extend(block)
            self.assertEqual(received,content)
            self.assertEqual(self.request("GET",f"/v1/downloads/{id}/98304",token=token)[0],416)
            for path in ("/v1/downloads/9/0","/v1/downloads/1/01","/v1/downloads/1/1","/v1/downloads/1/9999999999","/v1/downloads/private/0"):
                self.assertEqual(self.request("GET",path,token=token)[0],404)
            self.assertEqual(self.request("POST",f"/v1/downloads/{id}/0",{},token)[0],404)
            p.write_bytes(b"modified")
            self.assertEqual(self.request("GET",f"/v1/downloads/{id}/0",token=token)[0],409)
            self.assertEqual(len(self.request("GET","/v1/downloads",token=token)[1]["items"]),1)
            self.assertEqual(self.request("POST","/v1/logout",{},token)[0],200)
            self.assertEqual(self.request("GET",f"/v1/downloads/{id}/0",token=token)[0],401)

    def test_invalid_download_offer_refused(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td);p=root/"file";p.write_bytes(b"test")
            link=root/"alias";link.symlink_to(p)
            pipe=root/"fifo";os.mkfifo(pipe)
            for candidate in (link,pipe,root):
                result=subprocess.run([str(self.exe),"127.0.0.1","1",str(self.cert),str(self.key),"--offer",str(candidate)],capture_output=True,text=True,timeout=5)
                self.assertEqual(result.returncode,11)

    def test_upload_inbox_transaction(self):
        self.stop()
        with socket.socket() as sock:sock.bind(("127.0.0.1",0));self.port=sock.getsockname()[1]
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td);inbox=root/"inbox";inbox.mkdir(mode=0o700)
            self.start(inbox=inbox)
            data=bytes(range(256))*14;sha=hashlib.sha256(data).hexdigest()
            manifest={"manifest":f"{sha}-{len(data)}"}
            self.assertEqual(self.request("POST","/v1/uploads/start",manifest)[0],401)
            token=self.pair()
            self.assertIn("uploads",self.request("GET","/v1/status",token=token)[1]["capabilities"])
            self.assertEqual(self.request("POST","/v1/uploads/start",manifest,token)[0],200)
            self.assertEqual(self.request("POST","/v1/uploads/start",manifest,token)[0],409)
            self.assertEqual(self.request("POST","/v1/uploads/chunk/1536",{"data":data[:1536].hex()},token)[0],416)
            self.assertEqual(self.request("POST","/v1/uploads/chunk/0",{"data":"zz"},token)[0],400)
            self.assertEqual(self.request("POST","/v1/uploads/chunk/0",{"data":"00"},token)[0],400)
            self.assertEqual(self.request("POST","/v1/uploads/finish",{},token)[0],409)
            self.assertFalse((inbox/(sha+".bin")).exists())
            for offset in range(0,len(data),1536):
                self.assertEqual(self.request("POST",f"/v1/uploads/chunk/{offset}",{"data":data[offset:offset+1536].hex()},token)[0],200)
            code,result=self.request("POST","/v1/uploads/finish",{},token)
            self.assertEqual(code,200);self.assertEqual(result,{"sha256":sha,"stored":True})
            self.assertEqual((inbox/(sha+".bin")).read_bytes(),data)
            self.assertEqual(len(list(inbox.iterdir())),1)
            self.assertEqual(self.request("POST","/v1/uploads/start",manifest,token)[0],409)
            self.assertEqual(self.request("POST","/v1/uploads/start",{"manifest":"0"*64+"-1048577"},token)[0],400)
            wrong={"manifest":"0"*64+"-1"}
            self.assertEqual(self.request("POST","/v1/uploads/start",wrong,token)[0],200)
            self.assertEqual(self.request("POST","/v1/uploads/chunk/0",{"data":"01"},token)[0],200)
            self.assertEqual(self.request("POST","/v1/uploads/finish",{},token)[0],422)
            self.assertEqual(len(list(inbox.iterdir())),1)
            self.assertEqual(self.request("POST","/v1/uploads/start",wrong,token)[0],200)
            self.assertEqual(self.request("POST","/v1/uploads/abort",{},token)[0],200)
            self.assertEqual(len(list(inbox.iterdir())),1)
            collision=hashlib.sha256(b"r").hexdigest()
            self.assertEqual(self.request("POST","/v1/uploads/start",{"manifest":collision+"-1"},token)[0],200)
            self.assertEqual(self.request("POST","/v1/uploads/chunk/0",{"data":"72"},token)[0],200)
            (inbox/(collision+".bin")).write_bytes(b"keep")
            self.assertEqual(self.request("POST","/v1/uploads/finish",{},token)[0],409)
            self.assertEqual((inbox/(collision+".bin")).read_bytes(),b"keep")
            self.assertEqual(self.request("POST","/v1/uploads/start",wrong,token)[0],200)
            self.assertEqual(self.request("POST","/v1/logout",{},token)[0],200)
            self.assertEqual(len(list(inbox.iterdir())),2)
            self.assertEqual(self.request("POST","/v1/uploads/finish",{},token)[0],401)
    def test_inbox_requires_private_directory(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td);public=root/"public";public.mkdir(mode=0o755)
            result=subprocess.run([str(self.exe),"127.0.0.1","1",str(self.cert),str(self.key),"--inbox",str(public)],capture_output=True,text=True,timeout=5)
            self.assertEqual(result.returncode,12)
