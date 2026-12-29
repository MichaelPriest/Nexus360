"""Run a real TLS simulator using transient localhost credentials; nothing printed."""
import os
import pathlib
import subprocess
import sys
import tempfile
import threading

root = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "core" / "simulator"))
from server import Server, State, certificate

with tempfile.TemporaryDirectory() as directory:
    context, pin = certificate(directory)
    state = State()
    with Server(("127.0.0.1", 0), state, context) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            env = dict(os.environ, NEXUS_TEST_PORT=str(server.server_address[1]),
                       NEXUS_TEST_PIN=pin, NEXUS_TEST_CODE=state.code)
            subprocess.run(["cargo", "run", "--locked", "--quiet", "--manifest-path",
                            str(root / "core/rust/Cargo.toml"), "--example", "lab_smoke"],
                           env=env, check=True, timeout=180)
            assert state.attempts == 1, "wrong pin must never reach the pairing endpoint"
            assert not state.tokens, "logout must revoke token"
            print("Verified server: one pair request, no remaining session.")
        finally:
            server.shutdown()
            thread.join()
