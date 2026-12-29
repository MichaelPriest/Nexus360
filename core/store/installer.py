"""Host-only single-file installation. Exclusive trusted directories required."""
import os
import shutil
import tempfile
from pathlib import Path
from core.store.catalog import ID
from core.store.integrity import verify_stream

def install_file(staging, job_id, destination, item_id, size, digest):
    if not isinstance(item_id,str) or not ID.fullmatch(item_id):
        raise ValueError("invalid item identity")
    _, source = staging.paths(job_id)
    if source.is_symlink() or not source.is_file():
        raise ValueError("missing verified package")
    root = Path(destination)
    root.mkdir(parents=True, exist_ok=True)
    target = root / (item_id + ".package")
    if target.exists() or target.is_symlink():
        raise FileExistsError(target)
    fd, temp = tempfile.mkstemp(prefix=".nexus-", dir=root)
    try:
        with os.fdopen(fd,"wb") as out, source.open("rb") as inp:
            shutil.copyfileobj(inp,out,65536)
            out.flush()
            os.fsync(out.fileno())
        with open(temp,"rb") as inp:
            if not verify_stream(inp,size,digest):
                raise ValueError("installation integrity mismatch")
        os.link(temp,target)
        return target
    finally:
        os.unlink(temp)
