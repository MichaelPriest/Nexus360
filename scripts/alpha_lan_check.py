"""Observador UDP do Alpha 1; não instala, pareia ou controla o Xbox."""
import argparse
import datetime as dt
import ipaddress
import json
import pathlib
import socket
import time

PORT = 47361
REQUEST = b"NEXUS360_DISCOVER_V1"
EXPECTED = {"protocol": 1, "name": "Nexus360 Native Probe",
            "mode": "native-probe", "port": 0, "pairing": False}
LAN = tuple(ipaddress.IPv4Network(net) for net in
            ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16"))
# Match the console's entire usable link-local range, not Python's broader is_private.


def target_ip(value):
    try:
        addr = ipaddress.IPv4Address(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Informe um IPv4 literal da LAN.") from exc
    if (addr.packed[-1] in (0, 255) or not any(addr in net for net in LAN) or
            (addr in LAN[-1] and addr.packed[2] in (0, 255))):
        raise argparse.ArgumentTypeError("Somente IPv4 privado ou link-local válido.")
    return str(addr)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def valid_reply(payload):
    if len(payload) > 512:
        return False
    try:
        data = json.loads(payload.decode("utf-8"), object_pairs_hook=unique_object)
        return (isinstance(data, dict) and data.keys() == EXPECTED.keys()
                and all(type(data[key]) is type(value) and data[key] == value
                        for key, value in EXPECTED.items()))
    except (UnicodeError, ValueError, RecursionError):
        return False


def sample(addr, timeout=0.7, port=PORT):
    """Fresh ephemeral socket per sample; unrelated data is never recorded."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        invalid = False
        start = time.monotonic()
        sock.settimeout(timeout)
        try:
            sock.connect((addr, port))
            sock.send(REQUEST)
            while True:
                remaining = timeout - (time.monotonic() - start)
                if remaining <= 0:
                    return {"state": "invalid-reply" if invalid else "no-reply"}
                sock.settimeout(remaining)
                data, source = sock.recvfrom(513)
                if source == (addr, port) and valid_reply(data):
                    return {"state": "valid-probe", "rtt_ms": round((time.monotonic() - start)*1000, 2)}
                invalid = True
        except (TimeoutError, ConnectionRefusedError, ConnectionResetError):
            return {"state": "invalid-reply" if invalid else "no-reply"}
        except OSError as exc:
            return {"state": "socket-error", "errno": exc.errno}


def observe(addr, seconds, phase):
    started = dt.datetime.now(dt.timezone.utc).isoformat()
    start = time.monotonic()
    samples = []
    while time.monotonic() - start < seconds:
        elapsed = time.monotonic() - start
        result = sample(addr)
        result["elapsed_s"] = round(elapsed, 3)
        samples.append(result)
        print(f"{elapsed:6.1f}s  {result['state']}", flush=True)
        time.sleep(max(0, min(1 - (time.monotonic()-start-elapsed),
                              seconds-(time.monotonic()-start))))
    counts = {state: sum(s["state"] == state for s in samples)
              for state in ("valid-probe", "no-reply", "invalid-reply", "socket-error")}
    return {"format": "nexus-alpha-lan-v1", "phase": phase, "started_utc": started,
            "requested_seconds": seconds, "counts": counts, "samples": samples,
            "scope": "UDP only; unauthenticated; physical console and lifecycle not proven"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ip", type=target_ip, help="IP exibido pelo Xbox; sem busca automática")
    parser.add_argument("--seconds", type=int, default=75, choices=range(5, 181),
                        metavar="5..180")
    parser.add_argument("--phase", choices=("baseline", "cycles", "after-exit", "reconnect"),
                        required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True,
                        help="relatório JSON novo; não inclui endereço IP ou payload bruto")
    args = parser.parse_args()
    try:
        with args.output.open("x", encoding="utf-8") as output:
            result = observe(args.ip, args.seconds, args.phase)
            json.dump(result, output, indent=2)
            output.write("\n")
    except FileExistsError:
        parser.error("Relatório já existe; escolha um novo arquivo.")
    print(json.dumps(result["counts"]))
    # No response is expected after exit, but never proves the worker stopped.
    if result["counts"]["socket-error"] or result["counts"]["invalid-reply"]:
        return 2
    expected = args.phase in ("cycles", "reconnect")
    return 0 if bool(result["counts"]["valid-probe"]) == expected else 1


if __name__ == "__main__":
    raise SystemExit(main())
