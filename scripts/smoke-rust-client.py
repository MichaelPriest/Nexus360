"""Real TLS simulator, including a route-counted negative capability test."""
import os
import json
from urllib.parse import urlsplit, parse_qs
import pathlib
import subprocess
import sys
import tempfile
import threading

root = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "core" / "simulator"))
from server import Server, State, certificate, READ, Handler
from core.store.discovery_registry import DiscoveryRegistry

class TrackingHandler(Handler):
    def do_GET(self):
        with self.server.state.lock:
            self.server.paths.append(self.path)
        super().do_GET()

    def do_POST(self):
        with self.server.state.lock:
            self.server.paths.append(self.path)
        super().do_POST()

def run(denied):
    original = READ["/v1/status"]["capabilities"]
    READ["/v1/status"]["capabilities"] = [c for c in original if c != denied]
    try:
        with tempfile.TemporaryDirectory() as directory:
            context, pin = certificate(directory)
            manifest = pathlib.Path(directory) / "discovery.json"
            manifest.write_text(json.dumps({"version":1,"provider_id":"smoke","items":[
                {"item_id":f"port-{i:02}","title":f"Port A & B? {i:02}","kind":"port","state":"requires_assets"}
                for i in range(51)
            ]+[{"item_id":"app","title":"Homebrew fixture","kind":"homebrew"}]}))
            registry = DiscoveryRegistry(manifests=[manifest]) if not denied else None
            state = State(store_discovery=registry, companion_demo=not denied, player_demo=not denied)
            with Server(("127.0.0.1", 0), state, context) as server:
                server.paths = []
                server.RequestHandlerClass = TrackingHandler
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    env = dict(os.environ, NEXUS_TEST_PORT=str(server.server_address[1]),
                               NEXUS_TEST_PIN=pin, NEXUS_TEST_CODE=state.code,
                               NEXUS_TEST_MODE="simulator", NEXUS_TEST_DENIED=denied)
                    subprocess.run(["cargo", "run", "--locked", "--quiet", "--manifest-path",
                                    str(root / "core/rust/Cargo.toml"), "--example", "lab_smoke"],
                                   env=env, check=True, timeout=180)
                    assert state.attempts == 1, "wrong pin must never reach the pairing endpoint"
                    assert not state.tokens, "logout must revoke token"
                    if denied:
                        assert "/v1/" + denied not in server.paths, "unannounced route requested"
                    for section in ["library","files","dashboards","plugins","downloads"]:
                        if section != denied:
                            assert "/v1/" + section in server.paths
                    store_requests = [urlsplit(p) for p in server.paths if urlsplit(p).path == "/v1/store/discovery"]
                    if registry is None:
                        assert not store_requests, "unannounced discovery route requested"
                    else:
                        assert len(store_requests) == 2
                        for offset, route in zip(("0","50"),store_requests):
                            assert parse_qs(route.query) == {"offset":[offset],"limit":["50"],"q":["A & B?"],"kind":["port"],"provider":["smoke"]}
                    companion_routes = [p for p in server.paths if p.startswith("/v1/companion")]
                    if denied:
                        assert not companion_routes, "unannounced companion route requested"
                    else:
                        assert companion_routes.count("/v1/companion/media") == 5
                        assert companion_routes.count("/v1/companion/text") == 1
                        assert companion_routes.count("/v1/companion") == 7
                        assert "Olá" not in str(state.companion.__dict__)
                    assert server.paths.count("/v1/player") == (0 if denied else 1), "unexpected player route"
                    events = [urlsplit(p) for p in server.paths if urlsplit(p).path == "/v1/activity"]
                    assert len(events) == 2
                    assert parse_qs(events[0].query) == {"after":["0"],"limit":["50"]}
                    assert parse_qs(events[1].query) == {"after":["0" if denied else "6"],"limit":["50"]}
                    print("Verified server: one pair request, expected routes only, no remaining session.")
                finally:
                    server.shutdown()
                    thread.join()
    finally:
        READ["/v1/status"]["capabilities"] = original

run("")
run("plugins")
