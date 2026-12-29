"""Host preparation and inventory publication; not a console installer."""
import shutil
from pathlib import Path
from core.store.install_plan import prepare_install
from core.store.catalog import ID

def prepare_and_register(staging, library, job_id, provider_id, item_id, size, digest, declared_format):
    for value in (provider_id,item_id):
        if not isinstance(value,str) or not ID.fullmatch(value):
            raise ValueError("invalid identity")
    destination = library.root / provider_id
    destination.mkdir(parents=True,exist_ok=True)
    if destination.is_symlink() or destination.resolve().parent != library.root:
        raise ValueError("unsafe provider directory")
    prepared = prepare_install(staging,job_id,destination,item_id,size,digest,declared_format)
    try:
        library.register(provider_id,item_id,prepared)
    except Exception:
        path = Path(prepared["path"])
        if prepared["kind"] == "zip":
            shutil.rmtree(path)
        else:
            path.unlink()
        raise
    return prepared
