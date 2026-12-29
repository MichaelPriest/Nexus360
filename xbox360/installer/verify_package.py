"""Offline NexusConnect candidate review. Does not install, execute or authenticate binaries."""
import argparse
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import stat

MAX_BYTES = 32 * 1024 * 1024

def inspect(path: Path, expected_sha256: str):
    if path.name != "NexusConnect.xex":
        raise ValueError("Only an explicitly named NexusConnect.xex candidate is accepted")
    if not re.fullmatch(r"[a-fA-F0-9]{64}", expected_sha256):
        raise ValueError("Expected SHA-256 must come from an independently trusted source")
    before=path.lstat()
    if not stat.S_ISREG(before.st_mode) or not 4 < before.st_size <= MAX_BYTES:
        raise ValueError("Candidate must be a bounded regular file, not a link")
    digest=hashlib.sha256()
    flags=os.O_RDONLY|getattr(os,"O_BINARY",0)|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_NONBLOCK",0)
    fd=os.open(path,flags)
    with os.fdopen(fd,"rb") as f:
        opened=os.fstat(f.fileno())
        if (opened.st_dev,opened.st_ino)!=(before.st_dev,before.st_ino) or not stat.S_ISREG(opened.st_mode):
            raise ValueError("Candidate changed")
        header=f.read(4)
        if header!=b"XEX2":
            raise ValueError("Not an XEX2 header")
        digest.update(header)
        count=len(header)
        while True:
            chunk=f.read(65536)
            if not chunk:break
            count+=len(chunk)
            if count>MAX_BYTES:raise ValueError("Candidate exceeds size limit")
            digest.update(chunk)
        after=os.fstat(f.fileno())
        if count!=before.st_size or after.st_size!=before.st_size or after.st_mtime_ns!=before.st_mtime_ns:
            raise ValueError("Candidate changed during inspection")
    sha=digest.hexdigest()
    if not hmac.compare_digest(sha,expected_sha256.lower()):
        raise ValueError("SHA-256 mismatch")
    return {"filename":path.name,"size_bytes":count,"sha256":sha,"digest_matches":True,
            "header_matches":True,"signature_verified":False,"hardware_verified":False,
            "approved_for_install":False,"installed":False,
            "next":"Validate provenance, resident lifecycle and console recovery before any installation."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate",type=Path)
    p.add_argument("--expected-sha256",required=True)
    args=p.parse_args()
    try:result=inspect(args.candidate,args.expected_sha256)
    except (OSError,ValueError) as exc:p.exit(2,f"Rejected: {exc}\n")
    print(json.dumps(result,indent=2))

if __name__=="__main__":main()
