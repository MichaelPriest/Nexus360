"""Read-only host recovery audit. Run with exclusive publication ownership."""
from contextlib import closing

def audit_library(library):
    with closing(library.connect()) as db:
        registered = {row["relative_path"] for row in db.execute("SELECT relative_path FROM prepared_content")}
    missing = []
    for relative in sorted(registered):
        path = library.root / relative
        if path.is_symlink() or not path.exists() or not path.resolve().is_relative_to(library.root):
            missing.append(relative)
    candidates = []
    if library.root.is_dir():
        for provider in library.root.iterdir():
            if provider.is_symlink() or not provider.is_dir():
                continue
            for path in provider.iterdir():
                if path.is_symlink():
                    continue
                relative = path.relative_to(library.root).as_posix()
                if relative not in registered and (path.name.startswith("nexus-extract-") or path.name.startswith(".nexus-") or path.name.endswith(".package")):
                    candidates.append(relative)
    return {"missing":missing,"unregistered_candidates":sorted(candidates)}
