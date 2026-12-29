"""Host storage preflight; does not reserve disk blocks."""
import shutil

def check_capacity(staging, job_id, total, reserve=64*1024*1024, usage=shutil.disk_usage):
    if type(total) is not int or not 0 < total <= 2**40:
        raise ValueError("invalid total")
    if type(reserve) is not int or reserve < 0:
        raise ValueError("invalid reserve")
    partial, verified = staging.paths(job_id)
    if partial.is_symlink() or verified.is_symlink() or verified.exists():
        raise ValueError("unsafe staging state")
    offset = partial.stat().st_size if partial.exists() else 0
    if offset > total:
        raise ValueError("invalid partial size")
    free = usage(staging.root).free
    required = total - offset + reserve
    return {"free_bytes": free, "required_bytes": required, "allowed": free >= required}
