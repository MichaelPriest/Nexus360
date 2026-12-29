"""Real TLS simulator, including a route-counted negative capability test."""
import os
import pathlib
import subprocess
import sys
import tempfile
import threading

root = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "core" / "simulator"))
from server import Server, State, certificate, READ, Handler

class TrackingHandler(Handler):
    def do_GET(self):
        with self.server.state.lock:
            self.server.paths.append(self.path)
        super().do_GET()

def run(denied):
    original = READ["/v1/status"]["capabilities"]
    READ["/v1/status"]["capabilities"] = [c for c in original if c != denied]
    try:
        with tempfile.TemporaryDirectory() as directory:
            context, pin = certificate(directory)
            state = State()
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
                    print("Verified server: one pair request, expected routes only, no remaining session.")
                finally:
                    server.shutdown()
                    thread.join()
    finally:
        READ["/v1/status"]["capabilities"] = original

run("")
run("plugins")
