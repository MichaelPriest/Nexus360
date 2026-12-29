"""Local host staging; caller owns exclusive access to the trusted staging directory."""
import os
from pathlib import Path
from core.store.catalog import ID
from core.store.integrity import verify_stream

class Staging:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def paths(self, job_id):
        if not isinstance(job_id, str) or not ID.fullmatch(job_id):
            raise ValueError("invalid job ID")
        return self.root / (job_id + ".part"), self.root / (job_id + ".verified")

    def promote(self, job_id, size, digest):
        partial, verified = self.paths(job_id)
        if partial.is_symlink() or verified.is_symlink() or not partial.is_file():
            raise ValueError("invalid staged file")
        if verified.exists():
            raise FileExistsError(verified)
        with partial.open("rb") as stream:
            if not verify_stream(stream, size, digest):
                raise ValueError("package integrity mismatch")
        # Exclusive ownership is required; no concurrent writers or untrusted directory access.
        os.replace(partial, verified)
        return verified
