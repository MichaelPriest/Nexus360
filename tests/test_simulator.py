import http.client, json, ssl, tempfile, threading, unittest, hashlib, socket
from core.simulator.server import State, Server, certificate, READ, DISCOVERY, discovery_reply

class Integration(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        ctx,self.fp=certificate(self.tmp.name)
        self.state=State()
        self.server=Server(("127.0.0.1",0),self.state,ctx)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join(); self.tmp.cleanup()
    def request(self,method,path,body=None,token=None,pin=None):
        # Certificate pin checked BEFORE sending any credential.
        c=http.client.HTTPSConnection("127.0.0.1",self.server.server_port,context=ssl._create_unverified_context(),timeout=3)
        try:
            c.connect()
            if hashlib.sha256(c.sock.getpeercert(binary_form=True)).hexdigest()!=(pin or self.fp): raise ValueError("pin mismatch")
            headers={"Content-Type":"application/json"}
            if token: headers["Authorization"]="Bearer "+token
            c.request(method,path,json.dumps(body) if body is not None else None,headers)
            r=c.getresponse(); return r.status,json.loads(r.read())
        finally: c.close()
    def pair(self):
        s,b=self.request("POST","/v1/pair",{"code":self.state.code})
        self.assertEqual(s,200); return b["token"]
    def test_auth_and_services(self):
        for path in READ: self.assertEqual(self.request("GET",path)[0],401)
        token=self.pair()
        for path in READ: self.assertEqual(self.request("GET",path,token=token)[0],200)
        self.assertEqual(self.request("POST","/v1/input",{"button":"a"},token)[1]["mode"],"simulator")
        self.assertEqual(self.state.last_button,"a")
        self.assertEqual(self.request("POST","/v1/input",{"button":[]},token)[0],400)
        self.assertEqual(self.request("POST","/v1/logout",{},token)[0],200)
        self.assertEqual(self.request("GET","/v1/status",token=token)[0],401)
    def test_one_use(self):
        self.pair(); self.assertEqual(self.request("POST","/v1/pair",{"code":self.state.code})[0],403)
    def test_rate_limit(self):
        for _ in range(5): self.assertEqual(self.request("POST","/v1/pair",{"code":"bad"})[0],403)
        self.assertEqual(self.request("POST","/v1/pair",{"code":self.state.code})[0],403)
    def test_pin(self):
        with self.assertRaises(ValueError): self.request("POST","/v1/pair",{"code":self.state.code},pin="0"*64)
        self.assertEqual(self.state.attempts,0)
    def test_denied_mutations(self):
        token=self.pair()
        self.assertEqual(self.request("POST","/v1/files/delete",{"path":"../"},token)[0],404)
    def test_expiry(self):
        self.state.deadline=0
        self.assertEqual(self.request("POST","/v1/pair",{"code":self.state.code})[0],403)

class Discovery(unittest.TestCase):
    def test_protocol_and_invalid(self):
        self.assertIsNone(discovery_reply(b"invalid",47360))
        self.assertEqual(json.loads(discovery_reply(DISCOVERY,47360)),
                         {"protocol":1,"name":"Nexus360 Simulator","mode":"simulator","port":47360})
    def test_udp_loopback(self):
        from core.simulator.server import discovery
        # Reserve a UDP port briefly, then start an isolated daemon listener.
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as reserve:
            reserve.bind(("127.0.0.1",0)); port=reserve.getsockname()[1]
        threading.Thread(target=discovery,args=("127.0.0.1",port,47360),daemon=True).start()
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
            sock.settimeout(.25)
            for _ in range(8):
                sock.sendto(DISCOVERY,("127.0.0.1",port))
                try:
                    data,addr=sock.recvfrom(512)
                    self.assertEqual(addr[1],port)
                    self.assertEqual(json.loads(data)["mode"],"simulator")
                    break
                except TimeoutError: continue
            else: self.fail("No discovery response")

if __name__=="__main__": unittest.main()
