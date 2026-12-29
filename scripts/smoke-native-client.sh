#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
dest="${1:-$root/build/flutter}"
tmp="$(mktemp -d)"
pid=""
cleanup() {
  if [ -n "$pid" ]; then kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; fi
  rm -rf "$tmp"
}
trap cleanup EXIT
g++ -std=c++03 -Wall -Wextra -Werror "$root/core/native_host/server.cpp" -o "$tmp/nexus-tls" $(pkg-config --cflags --libs openssl)
openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj '/CN=Nexus360 smoke' -keyout "$tmp/key.pem" -out "$tmp/cert.pem" >/dev/null 2>&1
port="$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1]); s.close()')"
udp_port="$(python3 -c 'import socket; s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); s.bind(("127.0.0.1",0)); print(s.getsockname()[1]); s.close()')"
printf 'NEXUS-CATALOG-1\ngame\tABCDEF01\tJogo de teste\ndashboard\tlocal-dash\tPainel local\nplugin\tlocal-plugin\tExtensao local\n' > "$tmp/catalog.tsv"
mkdir "$tmp/share"
mkdir -m 700 "$tmp/inbox"
printf 'abc' > "$tmp/share/test.txt"
python3 -c 'import sys; open(sys.argv[1],"wb").write(bytes(range(256))*300)' "$tmp/offer.bin"
"$tmp/nexus-tls" 127.0.0.1 "$port" "$tmp/cert.pem" "$tmp/key.pem" "$udp_port" "$tmp/catalog.tsv" --share "$tmp/share" --offer "$tmp/offer.bin" --inbox "$tmp/inbox" > "$tmp/ready" &
pid=$!
for _ in $(seq 1 50); do
  if grep -q '^Mode: cpp-host' "$tmp/ready"; then break; fi
  kill -0 "$pid"
  sleep .1
done
grep -q '^Mode: cpp-host' "$tmp/ready"
export NEXUS_SMOKE_INBOX="$tmp/inbox"
export NEXUS_SMOKE_PORT="$port"
export NEXUS_SMOKE_PIN="$(sed -n 's/^TLS SHA256: //p' "$tmp/ready")"
export NEXUS_SMOKE_CODE="$(sed -n 's/^Pairing code: //p' "$tmp/ready")"
cd "$dest"
dart run tool/native_smoke.dart
