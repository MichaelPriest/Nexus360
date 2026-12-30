"""Apply an exact-pin experimental runtime policy; never force loader refcounts."""
import argparse
import hashlib
import json
import pathlib
import re

PIN_SOURCE = "dba4b152b2e76af04c529ec2c6e05f0103ce0c9ed3547c3815e07b7d1eeda295"
POLICY = "worker-exit-no-self-unload-v1"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def replace_once(text, before, after):
    if text.count(before) != 1:
        raise ValueError("upstream runtime anchor changed")
    return text.replace(before, after, 1)


def transform(text):
    # Keep upstream logging and thread creation, but do not interpret a module handle
    # as a private loader object or consume a reference we did not explicitly acquire.
    start = text.index("_Static_assert(offsetof(LDR_DATA_TABLE_ENTRY, load_count)")
    end = text.index("// Guards the log", start)
    if text[start:end].count("static HANDLE plugin_module;") != 1:
        raise ValueError("unexpected upstream loader declarations")
    text = text[:start] + "static unsigned int worker_started;\n" + text[end:]
    start = text.index("static uint32_t run(void *context)")
    end = text.index("uint32_t xsdk_plugin_entry(HANDLE module, uint32_t reason, void *reserved)\n{", start)
    old = text[start:end]
    if old.count("entry->load_count = 1;") != 1 or old.count("XexUnloadImageAndExitThread(plugin_module, 0);") != 1:
        raise ValueError("unexpected upstream unload implementation")
    text = text[:start] + """static uint32_t run(void *context)
{
    plugin_main((HANDLE)(uintptr_t)context);
    // Leave loader references untouched. An independently validated loader
    // must own module lifetime; returning from plugin_main only ends the worker.
    ExTerminateThread(0);
    return 0;
}

""" + text[end:]
    text = replace_once(text, "\tplugin_module = module;",
        """\t// Never create a second worker or reinitialize the live logging lock.
\tif (__atomic_exchange_n(&worker_started, 1u, __ATOMIC_ACQ_REL))
\t\treturn 1;""")
    text = replace_once(text, "(void *)run, NULL, flags)",
                        "(void *)run, (void *)(uintptr_t)module, flags)")
    if any(marker in text for marker in ("load_count", "LDR_DATA_TABLE_ENTRY", "XexUnloadImageAndExitThread", "plugin_module")):
        raise ValueError("forbidden loader manipulation remains")
    return text


def patch(data):
    if digest(data) != PIN_SOURCE:
        raise ValueError("unexpected SDK source hash; re-audit before patching")
    updated = transform(data.decode("utf-8")).encode("utf-8")
    return updated, {"policy": POLICY, "upstream_source_sha256": PIN_SOURCE,
                     "patched_source_sha256": digest(updated),
                     "scope": "worker exits; independent loader ownership and physical unload unverified",
                     "installation_authorized": False}


def verify_assembly(text):
    # Restrict checking to the actual linked run symbol; exact toolchain emits a named symbol.
    match = re.search(r"^[0-9a-f]+ <run>:\s*\n(.*?)(?=^[0-9a-f]+ <[^>]+>:|\Z)", text, re.M | re.S)
    if not match:
        raise ValueError("linked worker symbol missing")
    body = match[1]
    if len(re.findall(r"\bbl?\s+[^\n]*<ExTerminateThread>", body)) != 1:
        raise ValueError("expected one worker termination call")
    if "XexUnloadImageAndExitThread" in text or re.search(r"\bsth\s+[^\n]*64\(", body):
        raise ValueError("linked runtime contains forbidden unload/refcount pattern")
    if not re.search(r"\bbl?\s+[^\n]*<plugin_main>", body):
        raise ValueError("worker did not call plugin_main")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    apply = sub.add_parser("apply")
    apply.add_argument("source", type=pathlib.Path)
    apply.add_argument("metadata", type=pathlib.Path)
    verify = sub.add_parser("verify-assembly")
    verify.add_argument("assembly", type=pathlib.Path)
    args = parser.parse_args()
    if args.action == "apply":
        updated, info = patch(args.source.read_bytes())
        with args.metadata.open("x", encoding="utf-8") as metadata:
            json.dump(info, metadata, indent=2)
            metadata.write("\n")
        args.source.write_bytes(updated)
        print(info["policy"])
    else:
        verify_assembly(args.assembly.read_text())
        print("Linked worker termination policy verified; runtime behavior unverified")


if __name__ == "__main__":
    main()
