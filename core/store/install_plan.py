"""Conservative host routing; unsupported console formats fail closed."""
from core.store.package import identify_package
from core.store.integrity import verify_stream
from core.store.archive import extract_zip
from core.store.installer import install_file

def prepare_install(staging, job_id, destination, item, size, digest, declared_format):
    _, source = staging.paths(job_id)
    if source.is_symlink() or not source.is_file():
        raise ValueError("missing verified package")
    with source.open("rb") as stream:
        if not verify_stream(stream,size,digest):
            raise ValueError("package integrity mismatch")
    kind = identify_package(source)
    if declared_format == "archive" and kind == "zip":
        return {"state":"prepared","kind":kind,"path":str(extract_zip(source,destination))}
    if declared_format == "xex" and kind == "xex":
        return {"state":"prepared","kind":kind,"path":str(install_file(staging,job_id,destination,item,size,digest))}
    raise ValueError("unsupported or mismatched package format")
