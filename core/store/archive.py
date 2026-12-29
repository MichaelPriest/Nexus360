"""Host ZIP preflight; no extraction or execution."""
import re
import stat
import zipfile

def inspect_zip(path, max_bytes=8*1024**3, max_entries=10000):
    if type(max_bytes) is not int or max_bytes <= 0 or type(max_entries) is not int or max_entries <= 0:
        raise ValueError("invalid limits")
    seen = {}
    total = 0
    with zipfile.ZipFile(path) as archive:
        entries = archive.infolist()
        if len(entries) > max_entries:
            raise ValueError("too many entries")
        for entry in entries:
            name = entry.orig_filename
            parts = name.rstrip("/").split("/")
            if len(name) > 240 or any(not re.fullmatch(r"[A-Za-z0-9_ .()-]{1,42}", p) or p in (".","..") or p.endswith((".", " ")) for p in parts):
                raise ValueError("unsafe archive path")
            if entry.flag_bits & 1:
                raise ValueError("encrypted entry")
            mode = stat.S_IFMT(entry.external_attr >> 16)
            if mode not in (0, stat.S_IFREG, stat.S_IFDIR):
                raise ValueError("unsupported entry type")
            key = "/".join(parts).lower()
            if key in seen:
                raise ValueError("duplicate archive path")
            seen[key] = entry.is_dir()
            total += entry.file_size
            if total > max_bytes:
                raise ValueError("archive too large")
        for key in seen:
            parts = key.split("/")
            for i in range(1,len(parts)):
                parent = "/".join(parts[:i])
                if parent in seen and not seen[parent]:
                    raise ValueError("file directory collision")
    return {"entries":len(entries),"expanded_bytes":total}
