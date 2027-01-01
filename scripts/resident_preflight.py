"""Offline evidence checks for NexusConnect; never loads or approves a module."""
import argparse
import datetime as dt
import hashlib
import json
import pathlib
import re

from verify_resident_xex import BASE, inspect
from patch_resident_runtime import POLICY, PIN_SOURCE, verify_assembly

SDK_COMMIT = "6fc921789543ca47eb869419dfef9fac35912999"
FILES = {"NexusConnect.xex", "NexusConnect.elf", "STRUCTURE.json", "DISASSEMBLY.txt"}
POLICY_FILES = {"SDK-RUNTIME-POLICY.json", "SDK-RUNTIME-PATCH.diff"}
PATCHED_SHA = "6858b0d86062cc8ade24b28e43ebe3217f09b7b8365538f42f33d836b1431d18"
HEX40 = re.compile(r"[0-9a-f]{40}")
HEX64 = re.compile(r"[0-9a-f]{64}")
HEX32 = re.compile(r"0x[0-9a-fA-F]{8}")
LIMIT = 8 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path, limit=LIMIT):
    require(path.is_file() and not path.is_symlink(), f"not a regular file: {path.name}")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    require(len(data) <= limit, f"file exceeds limit: {path.name}")
    return data


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def read_json(path):
    return json.loads(read(path, 256 * 1024).decode("utf-8"), object_pairs_hook=unique_object)


def verify_package(folder, expected_build):
    require(HEX40.fullmatch(expected_build), "expected build must be a full commit SHA")
    build = read(folder / "BUILD-COMMIT.txt", 128).decode("ascii").strip()
    sdk = read(folder / "XSDK-COMMIT.txt", 128).decode("ascii").strip()
    require(build == expected_build and sdk == SDK_COMMIT, "unexpected build or SDK identity")
    listed = {}
    for line in read(folder / "SHA256SUMS.txt", 2048).decode("ascii").splitlines():
        fields = line.split("  ")
        require(len(fields) == 2 and HEX64.fullmatch(fields[0]) and
                fields[1] in FILES | POLICY_FILES and fields[1] not in listed, "invalid manifest entry")
        listed[fields[1]] = fields[0]
    require(set(listed) in (FILES, FILES | POLICY_FILES), "incomplete manifest")
    contents = {}
    for name, checksum in listed.items():
        data = read(folder / name)
        require(hashlib.sha256(data).hexdigest() == checksum, f"checksum mismatch: {name}")
        contents[name] = data
    structure = inspect(contents["NexusConnect.xex"], BASE)
    require(structure.get("diagnostic_build", build) == build, "embedded build differs from package")
    require(json.loads(contents["STRUCTURE.json"], object_pairs_hook=unique_object) == structure,
            "structure report does not match XEX")
    policy = "legacy-upstream-forced-refcount; do not install"
    if POLICY_FILES <= contents.keys():
        metadata = json.loads(contents["SDK-RUNTIME-POLICY.json"], object_pairs_hook=unique_object)
        require(metadata == {"policy": POLICY, "upstream_source_sha256": PIN_SOURCE,
                             "patched_source_sha256": PATCHED_SHA,
                             "scope": "worker exits; independent loader ownership and physical unload unverified",
                             "installation_authorized": False}, "unexpected SDK runtime policy")
        require(bool(contents["SDK-RUNTIME-PATCH.diff"]), "empty SDK runtime patch")
        verify_assembly(contents["DISASSEMBLY.txt"].decode("utf-8"))
        policy = POLICY
    return {"build_commit": build, "sdk_commit": sdk, **structure, "runtime_policy": policy,
            "provenance": "manifest and requested commit labels matched; GitHub run identity must be checked independently"}


def address(value):
    require(isinstance(value, str) and HEX32.fullmatch(value), "address must be 0x followed by 8 hex digits")
    return int(value, 16)


def check_map(snapshot, image):
    require(isinstance(snapshot, dict) and set(snapshot) == {"schema", "kernel", "captured_utc", "scope", "modules"},
            "invalid map schema")
    require(snapshot["schema"] == "nexus-module-map-v1" and snapshot["kernel"] == "2.0.17559.0",
            "unsupported kernel or schema")
    require(snapshot["scope"] == "all-loaded-modules-and-known-reservations",
            "partial map is insufficient")
    timestamp = snapshot["captured_utc"]
    require(isinstance(timestamp, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?Z", timestamp), "UTC capture timestamp required")
    dt.datetime.fromisoformat(timestamp[:-1] + "+00:00")
    result = inspect_intervals(snapshot["modules"], image)
    return {"captured_utc": timestamp, **result,
            "scope": "snapshot completeness, authenticity, current mappings and loader safety unverified"}


def inspect_intervals(modules, image):
    require(isinstance(modules, list) and 0 < len(modules) <= 4096, "empty or oversized map")
    start, end = int(image["base"], 16), int(image["image_end_exclusive"], 16)
    require(start == BASE and start < end <= start + 0x20000, "invalid candidate range")
    intervals, names = [], set()
    for module in modules:
        require(isinstance(module, dict) and set(module) == {"name", "base", "size_bytes"}, "invalid module row")
        name, size = module["name"], module["size_bytes"]
        require(isinstance(name, str) and 0 < len(name) <= 128 and name.isprintable(), "invalid module name")
        base = address(module["base"])
        require(type(size) is int and 0 < size <= 0x100000000 - base, "invalid module size")
        # Distinct images may share names; duplicate entries cannot be trusted.
        key = (name.casefold(), base)
        require(key not in names, "duplicate map row")
        names.add(key)
        intervals.append((base, base + size, name))
    # Unexpected overlaps make the snapshot ambiguous, even outside our image.
    intervals.sort()
    require(all(a[1] <= b[0] for a, b in zip(intervals, intervals[1:])), "overlapping map entries")
    collisions = [name for lo, hi, name in intervals if lo < end and start < hi]
    candidate_match = any(lo == start and hi == end and name.casefold() == "nexusconnect.xex"
                          for lo, hi, name in intervals)
    return {"entries": len(intervals), "collisions": collisions,
            "candidate_name_and_range_match": candidate_match,
            "observation": "collision-in-snapshot" if collisions else "no-overlap-in-supplied-snapshot"}


def compare_observations(before, during, after):
    def time_of(value):
        return dt.datetime.fromisoformat(value["captured_utc"][:-1] + "+00:00")
    require(time_of(before) < time_of(during) < time_of(after), "map capture order invalid")
    consistent = (not before["collisions"] and during["candidate_name_and_range_match"]
                  and len(during["collisions"]) == 1 and not after["collisions"])
    return {"observation": "consistent-with-appearance-and-disappearance" if consistent else
            "inconsistent-map-observations",
            "scope": "declared timestamps and map rows only; module identity, ownership and actual unload unverified"}


def check_log(raw, expected_build=None, expected_network=None):
    require(isinstance(raw, bytes) and len(raw) <= 65536, "oversized log")
    lines = raw.decode("ascii").splitlines()
    require(lines and lines[0] == "NexusConnect diagnostic BEGIN", "missing fresh BEGIN")
    ticks = 0
    delay_failed = False
    ended = False
    start = 1
    observed_build = None
    if len(lines) > start and lines[start].startswith("NexusConnect build "):
        match = re.fullmatch(r"NexusConnect build ([0-9a-f]{40})", lines[start])
        require(match is not None, "invalid log build marker")
        observed_build = match[1]
        start += 1
    require(observed_build == expected_build, "log build mismatch or missing marker")
    title_protocol = len(lines) > start and lines[start] == "NexusConnect title observation v1"
    require(not observed_build or title_protocol, "stamped log missing title protocol")
    title_samples = title_changes = title_unavailable = 0
    title_known = False
    pending_sample = False
    start += int(title_protocol)
    memory_protocol = title_protocol and len(lines) > start and lines[start] == "NexusConnect memory observation v1"
    pending_memory = False
    memory_samples = memory_unavailable = memory_low = memory_watch = 0
    minimum_system = None
    start += int(memory_protocol)
    network_protocol = memory_protocol and len(lines) > start and lines[start] == "NexusConnect network observation v1"
    require(expected_network is None or network_protocol == expected_network, "network protocol differs from binary")
    pending_network = False
    network_samples = network_unavailable = network_incomplete = network_observed = 0
    for line in lines[start + int(network_protocol):]:
        require(not ended, "unexpected line after END; one fresh capture required")
        match = re.fullmatch(r"NexusConnect heartbeat ([0-9]{1,2})", line)
        failure = re.fullmatch(r"NexusConnect delay failed after ([0-9]{1,2}) ticks", line)
        end = re.fullmatch(r"NexusConnect returning; ([0-9]{1,2}) ticks; unload NOT verified", line)
        sample = re.fullmatch(r"NexusConnect title sample tick=([0-9]{1,2}) state=(baseline|same|changed|unavailable)", line)
        memory = re.fullmatch(r"NexusConnect memory sample tick=([0-9]{1,2}) state=(unavailable|low|watch|observed)(?: total=([0-9]{1,7}) system=([0-9]{1,7}) title=([0-9]{1,7}))?", line)
        network = re.fullmatch(r"NexusConnect network sample tick=([0-9]{1,2}) state=(module-unavailable|exports-incomplete|exports-observed) exports=([0-9]{1,2})", line)
        if pending_network:
            require(network is not None, "missing network sample after memory")
        if pending_memory:
            require(memory is not None, "missing memory sample after title")
        if pending_sample:
            require(sample is not None, "missing title sample after heartbeat")
        if sample:
            require(title_protocol and pending_sample and int(sample[1]) == ticks, "unexpected title sample")
            state = sample[2]
            if state == "unavailable":
                title_known = False
                title_unavailable += 1
            else:
                require((state == "baseline") != title_known, "invalid title sample state")
                title_known = True
                title_changes += int(state == "changed")
            title_samples += 1
            pending_sample = False
            pending_memory = memory_protocol
        elif memory:
            require(memory_protocol and pending_memory and int(memory[1]) == ticks, "unexpected memory sample")
            state = memory[2]
            if state == "unavailable":
                require(memory[3] is None, "unavailable memory must omit counts")
                memory_unavailable += 1
            else:
                require(memory[3] is not None, "missing memory counts")
                total, system, title = map(int, memory.groups()[2:])
                require(0 < total <= 1048576 and system <= total and title <= total, "invalid memory counts")
                expected = "low" if system < 2048 else "watch" if system < 4096 else "observed"
                require(state == expected, "invalid memory state")
                memory_low += int(state == "low")
                memory_watch += int(state == "watch")
                minimum_system = system if minimum_system is None else min(system, minimum_system)
            memory_samples += 1
            pending_memory = False
            pending_network = network_protocol
        elif network:
            require(network_protocol and pending_network and int(network[1]) == ticks, "unexpected network sample")
            state, count = network[2], int(network[3])
            require((state == "module-unavailable" and count == 0) or
                    (state == "exports-incomplete" and 0 <= count < 12) or
                    (state == "exports-observed" and count == 12), "invalid network state or count")
            network_samples += 1
            network_unavailable += int(state == "module-unavailable")
            network_incomplete += int(state == "exports-incomplete")
            network_observed += int(state == "exports-observed")
            pending_network = False
        elif match:
            require(not delay_failed and int(match[1]) == ticks + 1 and ticks < 24, "invalid heartbeat order")
            ticks += 1
            pending_sample = title_protocol
        elif failure:
            require(not delay_failed and ticks < 24 and int(failure[1]) == ticks, "invalid failure count")
            delay_failed = True
        elif end:
            require(int(end[1]) == ticks and (delay_failed or ticks == 24), "invalid END count")
            ended = True
        else:
            raise ValueError("unrecognized log line")
    observation = "complete-return-log" if ended and not delay_failed else (
        "delay-failure" if delay_failed else "incomplete-log")
    return {"ticks": ticks, "return_logged": ended, "observation": observation,
            "diagnostic_build": observed_build,
            "title_observation_protocol": 1 if title_protocol else None,
            "title_samples": title_samples, "title_handle_changes": title_changes,
            "title_unavailable": title_unavailable,
            "memory_observation_protocol": 1 if memory_protocol else None,
            "memory_samples": memory_samples, "memory_unavailable": memory_unavailable,
            "memory_low": memory_low, "memory_watch": memory_watch,
            "minimum_system_available_pages": minimum_system,
            "network_observation_protocol": 1 if network_protocol else None,
            "network_samples": network_samples, "network_module_unavailable": network_unavailable,
            "network_exports_incomplete": network_incomplete, "network_exports_observed": network_observed,
            "scope": "text only; timing, origin, title identity, residency, physical execution and actual unload unverified"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=pathlib.Path)
    parser.add_argument("--build", required=True, help="commit SHA from independently verified CI run")
    parser.add_argument("--map", type=pathlib.Path, required=True)
    parser.add_argument("--during", type=pathlib.Path, help="optional during-run map from a separately authorized test")
    parser.add_argument("--after", type=pathlib.Path, help="optional post-run map from a separately authorized test")
    parser.add_argument("--log", type=pathlib.Path)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    args = parser.parse_args()
    try:
        image = verify_package(args.package, args.build)
        mapped = check_map(read_json(args.map), image)
        require(bool(args.during) == bool(args.after), "during and after maps must be supplied together")
        sequence = None
        if args.during:
            during = check_map(read_json(args.during), image)
            after = check_map(read_json(args.after), image)
            sequence = compare_observations(mapped, during, after)
        logs = check_log(read(args.log, 65536), image.get("diagnostic_build"), bool(image.get("network_observation_protocol"))) if args.log else None
        report = {"image": image, "map": mapped, "sequence": sequence, "log": logs, "installation_authorized": False,
                  "status": "review-only; do not load on console"}
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(report, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
    except (ValueError, OSError, UnicodeError, RecursionError) as exc:
        print(f"Preflight rejected: {exc}")
        return 2
    print("Report created for review only. Installation is not authorized.")
    return 1 if (mapped["collisions"] or (logs and logs["observation"] != "complete-return-log")
                 or (sequence and sequence["observation"] != "consistent-with-appearance-and-disappearance")) else 0


if __name__ == "__main__":
    raise SystemExit(main())
