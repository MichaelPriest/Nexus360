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
    def test_activity_authenticated_cursor_and_privacy(self):
        from core.simulator.companion import CompanionDemo
        self.state.companion=CompanionDemo()
        route="/v1/activity"
        self.assertEqual(self.request("GET",route)[0],401)
        token=self.pair()
        self.assertIn("activity_simulated",self.request("GET","/v1/status",token=token)[1]["capabilities"])
        self.assertEqual(self.request("GET",route,token=token)[1]["items"],[])
        self.assertEqual(self.request("POST","/v1/input",{"button":"a"},token)[0],200)
        self.assertEqual(self.request("POST","/v1/companion/media",{"command":"play"},token)[0],200)
        self.assertEqual(self.request("POST","/v1/companion/text",{"text":"private fixture"},token)[0],200)
        self.assertEqual(self.request("POST","/v1/companion/media",{"command":"invalid"},token)[0],400)
        status,page=self.request("GET",route+"?after=0&limit=2",token=token)
        self.assertEqual(status,200)
        self.assertEqual([e["kind"] for e in page["items"]],["input_received","media_changed"])
        self.assertEqual(page["next_cursor"],2)
        page=self.request("GET",route+"?after=2",token=token)[1]
        self.assertEqual(page["items"],[{"sequence":3,"kind":"keyboard_submitted"}])
        self.assertNotIn("private fixture",str(page))
        for suffix in ("?after=","?limit=","?after=-1","?after=999","?limit=0","?limit=101","?after=1&after=2","?bad=1"):
            self.assertEqual(self.request("GET",route+suffix,token=token)[0],400)
        self.request("POST","/v1/logout",{},token)
        self.assertEqual(self.request("GET",route,token=token)[0],401)
    def test_store_discovery_is_read_only(self):
        from pathlib import Path
        from core.store.discovery_registry import DiscoveryRegistry
        from core.store.providers import ProviderRegistry
        from core.store.jobs import JobQueue
        root = Path(self.tmp.name)
        source = root/"featured.json"
        source.write_text(json.dumps({"homebrew":[], "ports":[
            {"name":"Example Port", "game":{"url":"https://example.invalid/file"}}
        ]}))
        # A separate empty manifest registry allows the simulated queue to exist,
        # but the discovered title must never become a queueable catalog item.
        self.state.store = ProviderRegistry()
        self.state.jobs = JobQueue(root/"jobs.db")
        self.state.store_discovery = DiscoveryRegistry(omni_featured=[source])
        route = "/v1/store/discovery"
        self.assertEqual(self.request("GET",route)[0],401)
        token = self.pair()
        status, data = self.request("GET","/v1/status",token=token)
        self.assertEqual(status,200)
        self.assertIn("store_discovery",data["capabilities"])
        status, data = self.request("GET",route+"?kind=port&q=example&limit=1",token=token)
        self.assertEqual(status,200)
        self.assertEqual(data["total"],1)
        item = data["items"][0]
        self.assertFalse(item["installable"])
        self.assertNotIn("url",item)
        self.assertEqual(self.request("POST","/v1/store/jobs",{
            "provider_id":item["provider_id"], "item_id":item["item_id"]
        },token)[0],404)
        self.assertEqual(self.state.jobs.page(),[])
        for suffix in ("?limit=0","?kind=unknown","?q=x&q=y","?offset=","?bad=x"):
            self.assertEqual(self.request("GET",route+suffix,token=token)[0],400)
        self.state.store_discovery = None
        self.assertEqual(self.request("GET",route,token=token)[0],404)
    def test_companion_opt_in(self):
        token=self.pair()
        route="/v1/companion"
        self.assertNotIn("companion_controls_simulated",self.request("GET","/v1/status",token=token)[1]["capabilities"])
        self.assertEqual(self.request("GET",route,token=token)[0],404)
        self.assertEqual(self.request("POST",route+"/media",{"command":"play"},token)[0],404)
        from core.simulator.companion import CompanionDemo
        self.state.companion=CompanionDemo()
        self.assertIn("companion_controls_simulated",self.request("GET","/v1/status",token=token)[1]["capabilities"])
        self.assertEqual(self.request("GET",route)[0],401)
        self.assertEqual(self.request("POST",route+"/text",{"text":"hello"})[0],401)
        for command, expected in [("play","playing"),("pause","paused"),("stop","stopped")]:
            status,body=self.request("POST",route+"/media",{"command":command},token)
            self.assertEqual(status,200)
            self.assertEqual(body["media"]["state"],expected)
        self.assertEqual(self.request("POST",route+"/media",{"command":"forward"},token)[1]["media"]["position_seconds"],15)
        self.assertEqual(self.request("POST",route+"/media",{"command":"rewind"},token)[1]["media"]["position_seconds"],0)
        for invalid in ([], "launch", None):
            self.assertEqual(self.request("POST",route+"/media",{"command":invalid},token)[0],400)
        for invalid in ("", "x"*257, "é"*129, "a\n", "\ud800", []):
            self.assertEqual(self.request("POST",route+"/text",{"text":invalid},token)[0],400)
        status,body=self.request("POST",route+"/text",{"text":"Olá"},token)
        self.assertEqual(status,200)
        self.assertEqual(body,{"mode":"simulator","accepted_bytes":4})
        self.assertNotIn("Olá",str(self.state.companion.__dict__))
        self.state.companion.keyboard_open=False
        self.assertEqual(self.request("POST",route+"/text",{"text":"a"},token)[0],409)
        self.request("POST","/v1/logout",{},token)
        self.assertEqual(self.request("POST",route+"/media",{"command":"play"},token)[0],401)
    def test_player_opt_in_and_read_only(self):
        route = "/v1/player"
        self.assertEqual(self.request("GET", route)[0], 401)
        token = self.pair()
        self.assertNotIn("player_simulated", self.request("GET", "/v1/status", token=token)[1]["capabilities"])
        self.assertEqual(self.request("GET", route, token=token)[0], 404)
        self.state.player_demo = True
        self.assertIn("player_simulated", self.request("GET", "/v1/status", token=token)[1]["capabilities"])
        status, data = self.request("GET", route, token=token)
        self.assertEqual(status, 200)
        self.assertEqual(data["mode"], "simulator")
        self.assertEqual(data["player"]["gamerscore"], sum(g["earned_score"] for g in data["recent_games"]))
        self.assertTrue(all(0 <= g["unlocked"] <= g["total"] for g in data["recent_games"]))
        self.assertEqual(self.request("POST", route, {"gamerscore": 9999}, token)[0], 404)
        self.assertEqual(self.request("GET", route + "?id=another", token=token)[0], 404)
        self.assertEqual(self.request("GET", route, token=token)[1], data)
        self.request("POST", "/v1/logout", {}, token)
        self.assertEqual(self.request("GET", route, token=token)[0], 401)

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
