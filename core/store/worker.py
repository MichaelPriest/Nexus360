"""Single-step host worker. Resolver is trusted configuration, not catalog input."""
from core.store.http_transport import download

def run_once(queue, staging, resolve, allowed_hosts, bandwidth=None, gaming=lambda: False,
             allow_during_games=True, cancelled=lambda: False, transport=download):
    if cancelled():
        return None
    job = queue.claim_next(gaming(), allow_during_games)
    if job is None:
        return None
    ident = job["id"]
    try:
        source = resolve(job["provider_id"], job["item_id"])
        total = source["size_bytes"]
        digest = source["sha256"]
        written = transport(staging, ident, source["url"], allowed_hosts, total,
                            source.get("etag"), cancelled, bandwidth, gaming)
    except Exception:
        queue.finish_transfer(ident, False)
        raise
    if written != total or cancelled():
        queue.finish_transfer(ident, False)
        return "paused"
    queue.finish_transfer(ident, True)
    try:
        staging.promote(ident, total, digest)
    except Exception:
        queue.finish_verification(ident, False)
        raise
    queue.finish_verification(ident, True)
    return "verified"
