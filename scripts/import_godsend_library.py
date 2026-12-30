"""Convert a local GODSend-exported Aurora content.db to discovery metadata.

No Xbox connection, no GODSend service, no URLs, no game file transfer.
"""
import argparse
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.store.discovery import load_discovery

MAX_DB_BYTES = 64 * 1024 * 1024
MAX_ROWS = 4096
PROVIDER = "godsend-local"


def convert(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= MAX_DB_BYTES:
        raise ValueError("invalid local content.db size or path")
    with path.open("rb") as source:
        if source.read(16) != b"SQLite format 3\0":
            raise ValueError("not an Aurora SQLite database")
    # Exported copy only. Do not read a live DB/WAL or load any extensions.
    uri = path.resolve().as_uri() + "?mode=ro&immutable=1"
    conn = sqlite3.connect(uri, uri=True)
    try:
        conn.execute("PRAGMA query_only=ON")
        conn.execute("PRAGMA trusted_schema=OFF")
        budget = 10000
        def progress():
            nonlocal budget
            budget -= 1
            return int(budget <= 0)
        conn.set_progress_handler(progress, 1000)
        info = conn.execute("SELECT type,sql FROM sqlite_master WHERE name='ContentItems'").fetchall()
        if len(info) != 1 or info[0][0] != "table" or not info[0][1].upper().startswith("CREATE TABLE"):
            raise ValueError("ContentItems must be an ordinary table")
        rows = conn.execute("SELECT TitleId, TitleName FROM ContentItems LIMIT ?", (MAX_ROWS+1,)).fetchall()
        if len(rows) > MAX_ROWS:
            raise ValueError("library exceeds 4096 entries")
        unique = {}
        for raw_id, raw_name in rows:
            if type(raw_id) is not int or not -0x80000000 <= raw_id <= 0xffffffff:
                raise ValueError("invalid title ID")
            title_id = raw_id & 0xffffffff
            if title_id == 0:
                continue
            if not isinstance(raw_name, str) or not raw_name.strip():
                name = f"Title {title_id:08X}"
            else:
                name = raw_name.strip()
            # Multiple discs with the same title ID are collapsed; choose
            # the lexicographically first title deterministically.
            previous = unique.get(title_id)
            unique[title_id] = min(previous, name) if previous else name
        items = [dict(item_id=f"godsend-{title_id:08x}", title=name,
                      kind="xbox360", state="requires_pc")
                 for title_id, name in sorted(unique.items())]
        # Preserve only the strict discovery manifest fields. Do not include
        # Aurora directories, profiles, timestamps, settings.db or artwork.
        manifest = dict(version=1, provider_id=PROVIDER, items=items)
        load_discovery(json.dumps(manifest).encode("utf-8"))
        return manifest
    finally:
        conn.close()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("content_db", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    try:
        result = convert(a.content_db)
        with a.output.open("x", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
            f.write("\n")
    except (OSError, ValueError, sqlite3.Error, UnicodeError) as e:
        print(f"Import rejected: {e}", file=sys.stderr)
        return 2
    print(f"{len(result['items'])} title(s) exported as discovery metadata only.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
