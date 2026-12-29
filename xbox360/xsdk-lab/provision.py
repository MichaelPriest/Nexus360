"""Create an isolated one-use TLS laboratory identity on a trusted PC."""
import argparse
import hashlib
import os
import secrets
import ssl
import subprocess
from pathlib import Path

def provision(dest: Path):
    # Refuse existing paths, including existing console folders.
    dest.mkdir(mode=0o700, parents=False, exist_ok=False)
    cert=dest/"nexus-cert.pem"; key=dest/"nexus-key.pem"
    seed=secrets.token_bytes(32)
    code=secrets.token_bytes(16)
    subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","1",
                    "-subj","/CN=Nexus360 XSDK Lab","-keyout",str(key),"-out",str(cert)],
                   check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    key.chmod(0o600)
    fd=os.open(dest/"nexus-seed.bin",os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    with os.fdopen(fd,"wb") as stream:stream.write(seed+code)
    pin=hashlib.sha256(ssl.PEM_cert_to_DER_cert(cert.read_text())).hexdigest()
    return pin,code.hex()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("new_folder",type=Path)
    args=p.parse_args()
    pin,code=provision(args.new_folder)
    print("LOCAL LAB ONLY — copy files to isolated USB folder; do not share private key or seed.")
    print("TLS SHA256:",pin)
    print("One-time pairing code:",code)
    print("Use a fresh bundle for each run. Never commit generated files.")
if __name__=="__main__":main()
