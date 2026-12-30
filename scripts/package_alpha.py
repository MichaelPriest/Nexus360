"""Stage only verified, explicitly selected Alpha 1 foreground artifacts."""
import argparse
import hashlib
import json
import pathlib
import re
import shutil
import struct
import zipfile

HEX = re.compile(r"^[a-f0-9]{40}$")
KINDS = ("xex", "android", "windows")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_sources(sources):
    require(isinstance(sources, dict), "source metadata must be an object")
    for field in ("source_commit", "xsdk_commit"):
        require(isinstance(sources.get(field), str) and HEX.fullmatch(sources[field]), f"invalid {field}")
    require(set(sources["artifacts"]) == set(KINDS), "unexpected artifact kinds")
    for kind in KINDS:
        entry = sources["artifacts"][kind]
        require(all(type(entry.get(k)) is int and entry[k] > 0 for k in ("run", "id")), "invalid run or artifact")
        require(all(isinstance(entry.get(k), str) and entry[k] for k in ("name", "workflow")), "missing artifact identity")


def verify_run(sources, kind, run, artifact):
    """API responses obtained with read-only GitHub token in CI."""
    check_sources(sources)
    entry = sources["artifacts"][kind]
    require(run.get("id") == entry["run"] and run.get("name") == entry["workflow"], "wrong workflow")
    require(run.get("head_sha") == sources["source_commit"], "run commit mismatch")
    require(run.get("event") == "push" and run.get("status") == "completed" and run.get("conclusion") == "success", "run not approved")
    require(artifact.get("id") == entry["id"] and artifact.get("name") == entry["name"], "wrong artifact")
    require(artifact.get("expired") is False and artifact.get("workflow_run", {}).get("id") == entry["run"], "artifact unavailable or wrong run")


def regular(root, name):
    path = root / name
    require(path.is_file() and not path.is_symlink(), f"missing regular file: {name}")
    return path


def check_xex(path):
    with path.open("rb") as stream:
        header = stream.read(24)
    require(path.stat().st_size > 4096 and len(header) == 24 and header[:4] == b"XEX2", "invalid XEX")
    require(struct.unpack_from(">I", header, 4)[0] == 1, "foreground title required, resident module not accepted")


def check_exe(path):
    with path.open("rb") as stream:
        dos = stream.read(64)
        require(len(dos) == 64 and dos[:2] == b"MZ", "invalid DOS header")
        offset = struct.unpack_from("<I", dos, 60)[0]
        require(64 <= offset <= min(path.stat().st_size - 26, 1024 * 1024), "invalid PE offset")
        stream.seek(offset)
        pe = stream.read(26)
        require(pe[:4] == b"PE\0\0" and struct.unpack_from("<H", pe, 4)[0] == 0x8664 and struct.unpack_from("<H", pe, 24)[0] == 0x20b, "Windows x64 PE32+ required")


def check_apk(path):
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        require(names.count("AndroidManifest.xml") == 1 and names.count("classes.dex") == 1, "APK manifest or DEX missing")
        require(archive.testzip() is None, "APK CRC invalid")


def stage(sources, inputs, output):
    check_sources(sources)
    require(not output.exists(), "output already exists")
    xex_dir, apk_dir, exe_dir = (inputs / k for k in KINDS)
    xex = regular(xex_dir, "NexusAlphaProbe.xex")
    apk = regular(apk_dir, "app-debug.apk")
    exe = regular(exe_dir, "nexus360-desktop.exe")
    for folder in (xex_dir, exe_dir):
        require(regular(folder, "BUILD-COMMIT.txt").read_text().strip() == sources["source_commit"], "build commit mismatch")
    require(regular(xex_dir, "XSDK-COMMIT.txt").read_text().strip() == sources["xsdk_commit"], "SDK commit mismatch")
    expected = digest(xex)
    require(regular(xex_dir, "SHA256SUMS.txt").read_text().split() == [expected, xex.name], "XEX checksum mismatch")
    check_xex(xex)
    check_exe(exe)
    check_apk(apk)
    files = {
        "Xbox360-FOREGROUND-ONLY/NexusAlphaProbe.xex": xex,
        "Android/Nexus360-debug.apk": apk,
        "Windows/nexus360-desktop.exe": exe,
    }
    for name in ("README.md", "alpha1-test-plan.md", "Nexus360-LICENSE.txt", "XSDK-LICENSE.txt", "THIRD_PARTY_NOTICES.md"):
        files["Xbox360-FOREGROUND-ONLY/" + name] = regular(xex_dir, name)
    for name in ("LICENSE", "core-Cargo.lock", "desktop-Cargo.lock"):
        files["Windows/" + name] = regular(exe_dir, name)
    repo = pathlib.Path(__file__).resolve().parents[1]
    files["Windows/alpha_lan_check.py"] = regular(repo / "scripts", "alpha_lan_check.py")
    files["PLANO-DE-TESTE.md"] = regular(repo / "docs", "alpha1-test-plan.md")
    output.mkdir(parents=True)
    for name, source in files.items():
        dest = output / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
    (output / "LEIA-PRIMEIRO.txt").write_text(
        "Nexus360 Alpha 1 — diagnóstico foreground\n"
        "NexusAlphaProbe.xex NÃO é um plugin residente. Nunca incluir no launch.ini.\n"
        "Execute manualmente em console modificado isolado e siga PLANO-DE-TESTE.md.\n"
        "APK debug e EXE experimental; o primeiro XEX apenas responde UDP, sem pareamento.\n"
        "Diagnóstico opcional via Python 3 no PC: Windows/alpha_lan_check.py.\n"
        "Nenhum destes binários foi homologado em hardware físico.\n"
        "Não há NexusConnect.xex, instalador, controle remoto real ou Guide personalizado.\n",
        encoding="utf-8",
    )
    (output / "PROVENANCE.json").write_text(json.dumps(sources, indent=2) + "\n", encoding="utf-8")
    paths = sorted(p for p in output.rglob("*") if p.is_file())
    (output / "SHA256SUMS.txt").write_text("".join(f"{digest(p)}  {p.relative_to(output).as_posix()}\n" for p in paths), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=pathlib.Path, required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    verify = sub.add_parser("verify-run")
    verify.add_argument("kind", choices=KINDS)
    verify.add_argument("run", type=pathlib.Path)
    verify.add_argument("artifact", type=pathlib.Path)
    package = sub.add_parser("stage")
    package.add_argument("inputs", type=pathlib.Path)
    package.add_argument("output", type=pathlib.Path)
    args = parser.parse_args()
    sources = json.loads(args.sources.read_text())
    if args.command == "verify-run":
        verify_run(sources, args.kind, json.loads(args.run.read_text()), json.loads(args.artifact.read_text()))
    else:
        stage(sources, args.inputs, args.output)


if __name__ == "__main__":
    main()
