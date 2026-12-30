"""Opt-in local cover thumbnails, no external URL or filesystem paths in responses."""
import hashlib
import os
import stat
import struct
from pathlib import Path
from .catalog import ID

MAX_BYTES = 96 * 1024

def png_dimensions(data):
    if len(data) < 33 or len(data) > MAX_BYTES or data[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR":
        raise ValueError("invalid PNG thumbnail")
    w, h = struct.unpack(">II", data[16:24])
    if not 1 <= w <= 320 or not 1 <= h <= 440:
        raise ValueError("thumbnail dimensions exceed limit")
    return w, h

class ArtworkRegistry:
    def __init__(self, root, discovery):
        if discovery is None:
            raise ValueError("artwork requires discovery registry")
        self.root = Path(root)
        if self.root.is_symlink() or not self.root.is_dir():
            raise ValueError("invalid authorized artwork directory")
        self.root = self.root.resolve()
        self.discovery = discovery

    def read(self, provider, item):
        if any(not isinstance(v, str) or not ID.fullmatch(v) for v in (provider, item)):
            raise ValueError("invalid artwork identity")
        if not self.discovery.contains(provider, item):
            return None
        folder = self.root / provider
        path = folder / (item + ".png")
        if folder.is_symlink() or path.is_symlink() or not folder.is_dir() or not path.is_file():
            return None
        # Explicitly configured local owner directory. Never follow a
        # symlink or special file at the final component.
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
        if os.open in os.supports_dir_fd and hasattr(os, "O_DIRECTORY") and hasattr(os, "O_NOFOLLOW"):
            root_fd = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                folder_fd = os.open(provider, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=root_fd)
                try:
                    fd = os.open(item + ".png", flags, dir_fd=folder_fd)
                finally:
                    os.close(folder_fd)
            finally:
                os.close(root_fd)
        else:
            fd = os.open(path, flags)
        with os.fdopen(fd, "rb") as f:
            info = os.fstat(f.fileno())
            if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= MAX_BYTES:
                raise ValueError("invalid thumbnail file")
            data = f.read(MAX_BYTES + 1)
        png_dimensions(data)
        return {"provider_id":provider,"item_id":item,"format":"png",
                "sha256":hashlib.sha256(data).hexdigest(),"data_hex":data.hex()}
