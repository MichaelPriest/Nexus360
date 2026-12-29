"""Host-side verification of staged packages; never installs or executes them."""
import hashlib
import hmac
from core.store.catalog import HEX

def verify_stream(stream, expected_size, expected_sha256):
    if type(expected_size) is not int or not 0 < expected_size <= 2**40:
        raise ValueError("invalid expected size")
    if not isinstance(expected_sha256, str) or not HEX.fullmatch(expected_sha256):
        raise ValueError("invalid expected digest")
    digest = hashlib.sha256()
    total = 0
    while True:
        chunk = stream.read(min(1024 * 1024, expected_size - total + 1))
        if not chunk:
            break
        total += len(chunk)
        if total > expected_size:
            return False
        digest.update(chunk)
    return total == expected_size and hmac.compare_digest(digest.hexdigest(), expected_sha256.lower())
