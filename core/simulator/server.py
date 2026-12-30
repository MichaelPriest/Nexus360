"""Local-only reference server. No Xbox hardware access; no production credentials."""
import argparse, hashlib, hmac, json, secrets, socket, ssl, subprocess, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core.store.providers import ProviderRegistry
from core.store.jobs import JobQueue
from core.store.discovery_registry import DiscoveryRegistry
from core.store.artwork import ArtworkRegistry
import re
from core.simulator.companion import CompanionDemo, CAPABILITY
from core.simulator.activity import ActivityJournal
from core.simulator.player import CAPABILITY as PLAYER_CAPABILITY, snapshot as player_snapshot

DISCOVERY = b"NEXUS360_DISCOVER_V1"
MAX_BODY = 4096
BUTTONS = {"up","down","left","right","a","b","x","y","lb","rb","lt","rt","start","back","guide"}
READ = {
    "/v1/status": {"mode":"simulator","dashboard":"Simulador","title":None,"cpu_c":None,"gpu_c":None,"storage_bytes":None,"capabilities":["status","input","library","files","dashboards","plugins","downloads","logout"]},
    "/v1/library": {"items":[{"name":"Exemplo homebrew","id":"demo"}]},
    "/v1/files": {"items":[{"name":"demo","kind":"directory"}],"read_only":True},
    "/v1/dashboards": {"items":[]},
    "/v1/plugins": {"items":[]},
    "/v1/downloads": {"items":[]},
}
class State:
    def __init__(self, store=None, jobs=None, store_discovery=None, companion_demo=False, player_demo=False, artwork=None):
        self.companion = CompanionDemo() if companion_demo else None
        self.activity = ActivityJournal()
        self.player_demo = player_demo
        self.store = store
        self.store_discovery = store_discovery
        self.artwork = artwork
        self.jobs = jobs
        self.code = secrets.token_hex(16)
        self.deadline = time.monotonic()+300
        self.attempts = 0
        self.tokens = {}
        self.lock = threading.Lock()
        self.last_button = None
    def pair(self, code):
        with self.lock:
            if self.attempts >= 5 or time.monotonic() > self.deadline: return None
            self.attempts += 1
            if not isinstance(code,str) or not hmac.compare_digest(code.encode(),self.code.encode()): return None
            token = secrets.token_urlsafe(32)
            self.tokens[token] = time.monotonic()+3600
            self.deadline = 0
            return token
    def auth(self, token):
        with self.lock:
            return self.tokens.get(token,0)>time.monotonic()
class Handler(BaseHTTPRequestHandler):
    server_version = "NexusReference/0.1"
    def setup(self):
        self.request.settimeout(5)
        super().setup()
    def log_message(self,*args): pass
    def reply(self,status,data):
        b=json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(b)))
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(b)
    def authorized(self):
        h=self.headers.get("Authorization","")
        return h.startswith("Bearer ") and self.server.state.auth(h[7:])
    def do_GET(self):
        if not self.authorized(): return self.reply(401,{"error":"unauthorized"})
        if self.path == "/v1/status":
            status = dict(READ[self.path])
            status["capabilities"] = list(status["capabilities"]) + ["activity_simulated"]
            if self.server.state.store is not None:
                status["capabilities"].append("store_catalog")
            if self.server.state.store_discovery is not None:
                status["capabilities"].append("store_discovery")
            if self.server.state.artwork is not None:
                status["capabilities"].append("store_artwork")
            if self.server.state.jobs is not None:
                status["capabilities"].append("store_jobs_simulated")
            if self.server.state.companion is not None:
                status["capabilities"].append(CAPABILITY)
            if self.server.state.player_demo:
                status["capabilities"].append(PLAYER_CAPABILITY)
            return self.reply(200, status)
        if self.path == "/v1/player" and self.server.state.player_demo:
            return self.reply(200, player_snapshot())
        if self.path.split("?", 1)[0] == "/v1/activity":
            try:
                params = parse_qs(urlsplit(self.path).query, strict_parsing=True, keep_blank_values=True, max_num_fields=2)
                if any(k not in ("after", "limit") or len(v) != 1 for k,v in params.items()):
                    raise ValueError()
                with self.server.state.lock:
                    page = self.server.state.activity.page(int(params.get("after", ["0"])[0]), int(params.get("limit", ["50"])[0]))
            except ValueError:
                return self.reply(400, {"error":"invalid_cursor"})
            return self.reply(200, page)
        if self.path == "/v1/companion" and self.server.state.companion is not None:
            with self.server.state.lock:
                snapshot = self.server.state.companion.snapshot()
            return self.reply(200, snapshot)
        if self.path.split("?", 1)[0] == "/v1/store/artwork" and self.server.state.artwork is not None:
            try:
                params = parse_qs(urlsplit(self.path).query, strict_parsing=True, keep_blank_values=True, max_num_fields=2, errors="strict")
                if set(params) != {"provider", "item"} or any(len(v) != 1 for v in params.values()):
                    raise ValueError()
                result = self.server.state.artwork.read(params["provider"][0], params["item"][0])
            except (ValueError, UnicodeError, OSError):
                return self.reply(400, {"error":"invalid_artwork"})
            if result is None:
                return self.reply(404, {"error":"artwork_not_found"})
            return self.reply(200, result)
        if self.path.split("?", 1)[0] == "/v1/store/discovery" and self.server.state.store_discovery is not None:
            try:
                params = parse_qs(urlsplit(self.path).query, strict_parsing=True, keep_blank_values=True, max_num_fields=5, errors="strict")
                if any(k not in ("offset", "limit", "provider", "kind", "q") or len(v) != 1 for k,v in params.items()):
                    raise ValueError()
                page = self.server.state.store_discovery.page(
                    int(params.get("offset", ["0"])[0]), int(params.get("limit", ["50"])[0]),
                    params.get("provider", [None])[0], params.get("kind", [None])[0],
                    params.get("q", [None])[0])
            except (ValueError, UnicodeError):
                return self.reply(400, {"error":"invalid_page"})
            return self.reply(200, page)
        if self.path.split("?", 1)[0] == "/v1/store/catalog" and self.server.state.store is not None:
            try:
                params = parse_qs(urlsplit(self.path).query, strict_parsing=True, max_num_fields=2)
                if any(k not in ("offset", "limit") or len(v) != 1 for k,v in params.items()):
                    raise ValueError()
                page = self.server.state.store.page(int(params.get("offset", ["0"])[0]), int(params.get("limit", ["50"])[0]))
            except ValueError:
                return self.reply(400, {"error":"invalid_page"})
            return self.reply(200, page)
        if self.path.split("?", 1)[0] == "/v1/store/jobs" and self.server.state.jobs is not None:
            try:
                params = parse_qs(urlsplit(self.path).query, strict_parsing=True, max_num_fields=2)
                if any(k not in ("offset", "limit") or len(v) != 1 for k,v in params.items()):
                    raise ValueError()
                items = self.server.state.jobs.page(int(params.get("limit", ["50"])[0]), int(params.get("offset", ["0"])[0]))
            except ValueError:
                return self.reply(400, {"error":"invalid_page"})
            return self.reply(200, {"items":items,"mode":"simulator"})
        if self.path not in READ: return self.reply(404,{"error":"not_found"})
        return self.reply(200,READ[self.path])
    def do_POST(self):
        job_action = re.fullmatch(r"/v1/store/jobs/([0-9a-f]{32})/(pause|resume|cancel)", self.path)
        job_route = self.server.state.jobs is not None and (self.path == "/v1/store/jobs" or job_action is not None)
        companion_route = self.server.state.companion is not None and self.path in ("/v1/companion/media", "/v1/companion/text")
        if not job_route and not companion_route and self.path not in ("/v1/pair","/v1/input","/v1/logout"): return self.reply(404,{"error":"not_found"})
        if self.path!="/v1/pair" and not self.authorized(): return self.reply(401,{"error":"unauthorized"})
        try:
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<=MAX_BODY: raise ValueError()
            data=json.loads(self.rfile.read(n))
            if not isinstance(data,dict): raise ValueError()
        except (ValueError,UnicodeError): return self.reply(400,{"error":"invalid_body"})
        if companion_route:
            try:
                with self.server.state.lock:
                    state = self.server.state
                    if state.tokens.get(self.headers["Authorization"][7:], 0) <= time.monotonic():
                        return self.reply(401, {"error":"unauthorized"})
                    action = state.companion.media if self.path.endswith("/media") else state.companion.text
                    result = action(data)
                    state.activity.record("media_changed" if self.path.endswith("/media") else "keyboard_submitted")
                return self.reply(200, result)
            except ValueError as e:
                return self.reply(409 if str(e) == "keyboard_closed" else 400, {"error":str(e)})
        if job_route:
            try:
                if job_action:
                    job = self.server.state.jobs.transition(*job_action.groups())
                else:
                    provider, item = data.get("provider_id"), data.get("item_id")
                    offset = 0
                    found = False
                    while offset is not None:
                        page = self.server.state.store.page(offset, 100)
                        if any(x["provider_id"] == provider and x["item_id"] == item for x in page["items"]):
                            found = True
                            break
                        offset = page["next_offset"]
                    if not found:
                        return self.reply(404, {"error":"catalog_item_not_found"})
                    job = self.server.state.jobs.enqueue(provider, item)
                with self.server.state.lock:
                    self.server.state.activity.record("download_changed")
                return self.reply(200, {"job":job,"mode":"simulator"})
            except KeyError:
                return self.reply(404, {"error":"job_not_found"})
            except ValueError:
                return self.reply(400, {"error":"invalid_job"})
        if self.path=="/v1/pair":
            token=self.server.state.pair(data.get("code"))
            return self.reply(200,{"token":token,"expires_in":3600}) if token else self.reply(403,{"error":"pairing_denied"})
        if self.path=="/v1/logout":
            with self.server.state.lock: self.server.state.tokens.pop(self.headers["Authorization"][7:],None)
            return self.reply(200,{"ok":True})
        button=data.get("button")
        if not isinstance(button,str) or button not in BUTTONS: return self.reply(400,{"error":"invalid_button"})
        with self.server.state.lock:
            self.server.state.last_button=button
            self.server.state.activity.record("input_received")
        return self.reply(200,{"mode":"simulator","accepted":button})
class Server(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,addr,state,ctx):
        super().__init__(addr,Handler)
        self.state=state
        self.ctx=ctx
        self.slots=threading.BoundedSemaphore(8)
    def process_request(self,request,address):
        if not self.slots.acquire(False):
            request.close(); return
        try: super().process_request(request,address)
        except BaseException:
            self.slots.release(); raise
    def handle_error(self,request,address):
        # A client rejecting the certificate may close during handshake/read.
        import sys
        if not isinstance(sys.exc_info()[1], (OSError, ssl.SSLError)):
            super().handle_error(request,address)
    def process_request_thread(self,request,address):
        try:
            request.settimeout(5)
            with self.ctx.wrap_socket(request,server_side=True) as wrapped:
                super().process_request_thread(wrapped,address)
        except (OSError,ssl.SSLError): request.close()
        finally: self.slots.release()
def certificate(directory):
    cert=Path(directory)/"cert.pem"; key=Path(directory)/"key.pem"
    subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","1","-subj","/CN=Nexus360 simulator","-keyout",str(key),"-out",str(cert)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    fingerprint=hashlib.sha256(ssl.PEM_cert_to_DER_cert(cert.read_text())).hexdigest()
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version=ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(cert,key)
    return ctx,fingerprint
def discovery_reply(data,https_port):
    if data != DISCOVERY: return None
    return json.dumps({"protocol":1,"name":"Nexus360 Simulator","mode":"simulator","port":https_port}).encode()
def discovery(bind,port,https_port):
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
        sock.bind((bind,port))
        while True:
            data,addr=sock.recvfrom(256)
            reply=discovery_reply(data,https_port)
            if reply is not None: sock.sendto(reply,addr)
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--bind",default="127.0.0.1")
    parser.add_argument("--port",type=int,default=47360)
    parser.add_argument("--store-manifest", action="append", default=[], help="Explicit local catalog manifest; read-only")
    parser.add_argument("--store-discovery-manifest", action="append", default=[], help="Local metadata-only discovery manifest")
    parser.add_argument("--store-omni-featured", action="append", default=[], help="Local Omni360 featured.json; metadata only")
    parser.add_argument("--store-artwork-dir", help="Authorized local PNG thumbnails, metadata identity only")
    parser.add_argument("--store-godsend-db", help="Owner-exported Aurora content.db copy; automatic metadata discovery")
    parser.add_argument("--store-jobs-db", help="Opt-in persistent simulated queue database")
    parser.add_argument("--companion-demo", action="store_true", help="Opt-in synthetic media and keyboard controls")
    parser.add_argument("--player-demo", action="store_true", help="Opt-in synthetic read-only player and achievements")
    args=parser.parse_args()
    if args.store_jobs_db and not args.store_manifest:
        parser.error("--store-jobs-db requires --store-manifest")
    store = ProviderRegistry(args.store_manifest) if args.store_manifest else None
    store_discovery = DiscoveryRegistry(args.store_discovery_manifest, args.store_omni_featured, args.store_godsend_db) if args.store_discovery_manifest or args.store_omni_featured or args.store_godsend_db else None
    artwork = ArtworkRegistry(args.store_artwork_dir, store_discovery) if args.store_artwork_dir else None
    with tempfile.TemporaryDirectory() as d:
        ctx,fp=certificate(d); state=State(store, JobQueue(args.store_jobs_db) if args.store_jobs_db else None, store_discovery, args.companion_demo, args.player_demo, artwork)
        with Server((args.bind,args.port),state,ctx) as srv:
            threading.Thread(target=discovery,args=(args.bind,47361,args.port),daemon=True).start()
            print(f"SIMULATOR ONLY | TLS SHA256: {fp}\nPairing code (5 min, 5 tries): {state.code}",flush=True)
            srv.serve_forever()
if __name__=="__main__": main()
