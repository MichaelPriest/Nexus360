"""Host package signature detection, not executable or STFS validation."""
from pathlib import Path

SIGNATURES = {b"XEX2":"xex", b"XBEH":"xbe", b"CON ":"con", b"LIVE":"live", b"PIRS":"pirs", b"PK\x03\x04":"zip", b"PK\x05\x06":"zip"}

def identify_package(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError("not a regular package")
    with path.open("rb") as stream:
        header = stream.read(4)
    return SIGNATURES.get(header,"unknown")
