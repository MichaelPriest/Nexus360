"""Offline DashLaunch plan generator. Never changes the original or installs a plugin."""
import argparse
import hashlib
import json
import re
from pathlib import Path

PLUGIN_PATH = r"Hdd:\NexusConnect\NexusConnect.xex"
SECTION = re.compile(r"^[ \t]*\[([^\]]+)\][ \t]*(?:[;#].*)?$", re.I)
SLOT = re.compile(r"^([ \t]*plugin([1-5])[ \t]*=[ \t]*)(.*)$", re.I)

def plan(raw: bytes, target=PLUGIN_PATH):
    """Return new bytes/slot/status; preserve line endings, comments and all other entries."""
    if not re.fullmatch(r"(?:Hdd|Usb|Usb0|Usb1):\\[A-Za-z0-9 _.-]+(?:\\[A-Za-z0-9 _.-]+)*\\NexusConnect\.xex", target, re.I):
        raise ValueError("Invalid plugin path")
    if any(part in (".","..") for part in target[5:].split("\\")):
        raise ValueError("Traversal not allowed")
    if len(raw)>1024*1024 or b"\x00" in raw:
        raise ValueError("Unexpected launch.ini size/encoding")
    bom=b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b""
    text=raw[len(bom):].decode("latin1")
    lines=text.splitlines(keepends=True)
    nl="\r\n" if "\r\n" in text else "\n"
    sections=[]; active=False; slots={}; end=len(lines)
    for i,line in enumerate(lines):
        body=line.rstrip("\r\n")
        section=SECTION.fullmatch(body)
        if section:
            if active: end=i;active=False
            if section.group(1).strip().lower()=="plugins":
                sections.append(i);active=True;end=len(lines)
        elif active:
            match=SLOT.fullmatch(body)
            if not match:
                if re.match(r"^[ \t]*plugin[1-5]\b",body,re.I):
                    raise ValueError("Malformed slot")
                continue
            slot=int(match.group(2))
            if slot in slots: raise ValueError("Duplicate plugin slot")
            # Treat a comment as part of the line, preserve its whitespace.
            val=match.group(3)
            m=re.match(r"^(.*?)([ \t]+[;#].*|^[;#].*|)$",val)
            if not m: raise ValueError("Malformed plugin value")
            path=m.group(1).strip();comment=m.group(2)
            slots[slot]=(i,path,match.group(1),comment,line[len(body):])
    if len(sections)>1: raise ValueError("Duplicate Plugins section")
    for slot,(_,path,_,_,_) in slots.items():
        if path.lower()==target.lower():return raw,slot,"already_present"
        if path.lower().endswith("\\nexusconnect.xex"):
            raise ValueError("NexusConnect exists at a different path")
    # Prefer explicit empty entries before appending new ones.
    free=next((n for n in range(1,6) if n in slots and not slots[n][1]),None)
    if free:
        i,_,prefix,comment,ending=slots[free]
        if comment and not comment.startswith((" ","\t")):comment=" "+comment
        lines[i]=prefix+target+comment+ending
    else:
        free=next((n for n in range(1,6) if n not in slots),None)
        if free is None:raise ValueError("No free plugin slot")
        if not sections:
            if lines and not lines[-1].endswith(("\r","\n")):lines[-1]+=nl
            lines.append("[Plugins]"+nl)
            end=len(lines)
        if end>0 and not lines[end-1].endswith(("\r","\n")):lines[end-1]+=nl
        lines.insert(end,f"plugin{free} = {target}"+nl)
    return bom+"".join(lines).encode("latin1"),free,"planned"

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("--output",type=Path,help="New preview file; never overwrites an existing file")
    p.add_argument("--target",default=PLUGIN_PATH)
    args=p.parse_args()
    raw=args.source.read_bytes()
    preview,slot,status=plan(raw,args.target)
    if args.output:
        # Exclusive creation, including refusal of source file, symlink or existing preview.
        with args.output.open("xb") as f:f.write(preview)
    print(json.dumps({"status":status,"slot":slot,"original_sha256":hashlib.sha256(raw).hexdigest(),
                      "preview_sha256":hashlib.sha256(preview).hexdigest(),"installed":False,
                      "warning":"Diagnostic plugin is not ready for DashLaunch installation."},indent=2))

if __name__=="__main__":main()
