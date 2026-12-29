"""Host HTTPS transport for administrator-configured, authorized sources."""
import http.client
import ssl
from urllib.parse import urlsplit
from core.store.transfer import write_response

def download(staging, job_id, url, allowed_hosts, total, validator=None, cancelled=lambda: False, bandwidth=None, gaming=lambda: False):
    u = urlsplit(url)
    if (u.scheme != "https" or not u.hostname or u.hostname not in allowed_hosts
            or u.username is not None or u.password is not None or u.fragment
            or u.port not in (None, 443)):
        raise ValueError("source not allowed")
    partial, verified = staging.paths(job_id)
    if partial.is_symlink() or verified.is_symlink() or verified.exists():
        raise ValueError("unsafe staging state")
    offset = partial.stat().st_size if partial.exists() else 0
    headers = {"Accept-Encoding": "identity"}
    if offset and validator:
        headers.update({"Range": "bytes=%d-" % offset, "If-Range": validator})
    path = u.path or "/"
    if u.query:
        path += "?" + u.query
    conn = http.client.HTTPSConnection(u.hostname, 443, timeout=20, context=ssl.create_default_context())
    try:
        conn.request("GET", path, headers=headers)
        response = conn.getresponse()
        if response.status not in (200, 206):
            raise IOError("unexpected HTTP status %d" % response.status)
        pairs = response.getheaders()
        normalized = {}
        for key, value in pairs:
            key = key.lower()
            if key in normalized and key in ("content-length", "content-range", "etag", "content-encoding"):
                raise ValueError("ambiguous response headers")
            normalized[key] = value
        return write_response(staging, job_id, response, response.status, normalized, total, validator, cancelled, bandwidth, gaming)
    finally:
        conn.close()
