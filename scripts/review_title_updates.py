"""Review a local metadata-only TU JSON response; no downloads or installation."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.store.title_updates import MAX_BYTES, normalize


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("metadata", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--title-id", required=True)
    p.add_argument("--base-version", required=True)
    p.add_argument("--media-id")
    a = p.parse_args()
    try:
        if a.metadata.is_symlink() or not a.metadata.is_file():
            raise ValueError("expected a local regular metadata file")
        with a.metadata.open("rb") as src:
            raw = src.read(MAX_BYTES + 1)
        report = normalize(raw, title_id=a.title_id,
                           base_version=a.base_version, media_id=a.media_id)
        with a.output.open("x", encoding="utf-8") as dst:
            json.dump(report, dst, indent=2)
            dst.write("\n")
    except (OSError, ValueError) as exc:
        print(f"Review rejected: {exc}", file=sys.stderr)
        return 2
    print(f"{len(report['items'])} candidate(s); compatibility unverified; metadata only.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
