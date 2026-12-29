"""Host transfer body writer. Transport and exclusive staging ownership are external."""
from core.store.resume import response_plan
from core.store.storage import check_capacity

def write_response(staging, job_id, stream, status, headers, total, validator=None, cancelled=lambda: False, bandwidth=None, gaming=lambda: False):
    partial, verified = staging.paths(job_id)
    if partial.is_symlink() or verified.is_symlink() or verified.exists():
        raise ValueError("unsafe staging state")
    offset = partial.stat().st_size if partial.exists() else 0
    plan = response_plan(status, headers, offset, total, validator)
    if not check_capacity(staging, job_id, total)["allowed"]:
        raise OSError("insufficient staging capacity")
    written = offset if plan == "append" else 0
    with partial.open("ab" if plan == "append" else "wb") as target:
        while written < total:
            if cancelled():
                return written
            chunk = stream.read(min(65536, total-written))
            if not chunk:
                raise IOError("truncated response")
            if len(chunk) > total-written:
                raise IOError("oversized response")
            if bandwidth is not None and not bandwidth.wait(len(chunk), gaming(), cancelled):
                return written
            target.write(chunk)
            written += len(chunk)
        if stream.read(1):
            raise IOError("oversized response")
    return written
