import hashlib
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import resident_preflight as pre
from test_resident_xex import fixture


class Preflight(unittest.TestCase):
    def setUp(self):
        self.image = pre.inspect(fixture())

    def snapshot(self, modules):
        return {"schema": "nexus-module-map-v1", "kernel": "2.0.17559.0",
                "captured_utc": "2026-12-30T12:00:00Z",
                "scope": "all-loaded-modules-and-known-reservations", "modules": modules}

    def row(self, name, base, size):
        return {"name": name, "base": f"0x{base:08x}", "size_bytes": size}

    def test_collision_boundaries(self):
        base = pre.BASE
        rows = [self.row("left", base - 4096, 4096), self.row("right", base + 8192, 4096)]
        self.assertEqual(pre.check_map(self.snapshot(rows), self.image)["collisions"], [])
        rows = [self.row("collision", base - 4096, 4097)]
        self.assertEqual(pre.check_map(self.snapshot(rows), self.image)["collisions"], ["collision"])
        self.assertEqual(pre.check_map(self.snapshot([self.row("inside", base + 8191, 1)]), self.image)["collisions"], ["inside"])

    def test_reject_incomplete_or_ambiguous_maps(self):
        base = pre.BASE
        row = self.row("one", base, 4096)
        good = self.snapshot([row])
        for snapshot in (good | {"kernel": "2.0.12345.0"}, good | {"scope": "partial"},
                         good | {"captured_utc": "unknown"}, self.snapshot([]),
                         self.snapshot([row, row]),
                         self.snapshot([row, self.row("two", base+1, 4096)]),
                         self.snapshot([self.row("bad", 0xfffffffe, 4)]),
                         self.snapshot([row | {"size_bytes": True}])):
            with self.subTest(snapshot=snapshot), self.assertRaises(ValueError):
                pre.check_map(snapshot, self.image)

    def test_ordered_map_observations(self):
        base = pre.BASE
        baseline = self.snapshot([self.row("system", base-4096, 4096)])
        during = self.snapshot([self.row("NexusConnect.xex", base, 8192)]) | {
            "captured_utc": "2026-12-30T12:00:10Z"}
        after = baseline | {"captured_utc": "2026-12-30T12:02:30Z"}
        a, b, c = (pre.check_map(s, self.image) for s in (baseline, during, after))
        self.assertEqual(pre.compare_observations(a, b, c)["observation"],
                         "consistent-with-appearance-and-disappearance")
        self.assertEqual(pre.compare_observations(a, b, b | {"captured_utc": c["captured_utc"]})["observation"],
                         "inconsistent-map-observations")
        with self.assertRaises(ValueError):
            pre.compare_observations(a, c, b)

    def test_log_sequence(self):
        begin = b"NexusConnect diagnostic BEGIN\n"
        ticks = b"".join(f"NexusConnect heartbeat {i}\n".encode() for i in range(1, 25))
        end = b"NexusConnect returning; 24 ticks; unload NOT verified\n"
        self.assertEqual(pre.check_log(begin + ticks + end)["observation"], "complete-return-log")
        self.assertEqual(pre.check_log(begin + ticks)["observation"], "incomplete-log")
        failed = begin + b"NexusConnect delay failed after 0 ticks\nNexusConnect returning; 0 ticks; unload NOT verified\n"
        self.assertEqual(pre.check_log(failed)["observation"], "delay-failure")
        for data in (b"", begin+end, begin+ticks+end+begin, begin+b"NexusConnect heartbeat 2\n",
                     begin+b"NexusConnect heartbeat 1\nNexusConnect heartbeat 1\n", begin+b"other\n"):
            with self.subTest(data=data[:100]), self.assertRaises(ValueError):
                pre.check_log(data)

    def test_title_observation_log(self):
        begin = b"NexusConnect diagnostic BEGIN\nNexusConnect title observation v1\n"
        def pair(tick, state):
            return f"NexusConnect heartbeat {tick}\nNexusConnect title sample tick={tick} state={state}\n".encode()
        states = ["baseline", "same", "changed", "unavailable", "baseline"] + ["same"] * 19
        complete = begin + b"".join(pair(i, state) for i, state in enumerate(states, 1))
        complete += b"NexusConnect returning; 24 ticks; unload NOT verified\n"
        result = pre.check_log(complete)
        self.assertEqual(result["observation"], "complete-return-log")
        self.assertEqual((result["title_samples"], result["title_handle_changes"],
                          result["title_unavailable"]), (24, 1, 1))
        self.assertEqual(pre.check_log(begin + b"NexusConnect heartbeat 1\n")["observation"], "incomplete-log")
        for data in (begin + pair(1, "same"), begin + pair(1, "changed"),
                     begin + pair(1, "baseline") + pair(2, "baseline"),
                     begin + pair(1, "unavailable") + pair(2, "changed"),
                     begin + b"NexusConnect heartbeat 1\n" + pair(2, "baseline"),
                     begin + pair(1, "baseline") + b"NexusConnect title sample tick=1 state=same\n",
                     begin + pair(1, "baseline").replace(b"tick=1", b"tick=2"),
                     complete.replace(b"NexusConnect title sample tick=24 state=same\n", b""),
                     complete.replace(b"NexusConnect title observation v1\n", b"")):
            with self.subTest(data=data[:150]), self.assertRaises(ValueError):
                pre.check_log(data)

    def test_memory_observation_log(self):
        begin = b"NexusConnect diagnostic BEGIN\nNexusConnect title observation v1\nNexusConnect memory observation v1\n"
        def pair(tick, memory):
            title = "baseline" if tick == 1 else "same"
            return (f"NexusConnect heartbeat {tick}\nNexusConnect title sample tick={tick} state={title}\n"
                    f"NexusConnect memory sample tick={tick} state={memory}\n").encode()
        first = pair(1, "low total=131072 system=2047 title=100")
        second = pair(2, "watch total=131072 system=2048 title=100")
        third = pair(3, "unavailable")
        end = b"NexusConnect returning; 24 ticks; unload NOT verified\n"
        complete = begin + first + second + third + b"".join(
            pair(i, "observed total=131072 system=4096 title=100") for i in range(4, 25)) + end
        result = pre.check_log(complete)
        self.assertEqual((result["memory_samples"], result["memory_low"], result["memory_watch"],
                          result["memory_unavailable"], result["minimum_system_available_pages"]),
                         (24, 1, 1, 1, 2047))
        self.assertEqual(result["observation"], "complete-return-log")
        self.assertEqual(pre.check_log(begin + first.rsplit(b"\n", 2)[0] + b"\n")["observation"], "incomplete-log")
        for invalid in ("low total=131072 system=2048 title=100", "watch", "unavailable total=1 system=0 title=0",
                        "observed total=131072 system=131073 title=0",
                        "low total=0 system=0 title=0", "low total=131072 system=0 title=131073"):
            with self.assertRaises(ValueError):
                pre.check_log(begin + pair(1, invalid))
        for invalid in (complete.replace(first, first.rsplit(b"\n", 2)[0] + b"\n"),
                        complete.replace(b"memory sample tick=2", b"memory sample tick=1"),
                        complete.replace(b"NexusConnect memory observation v1\n", b"")):
            with self.assertRaises(ValueError):
                pre.check_log(invalid)

    def test_network_observation_log(self):
        begin = (b"NexusConnect diagnostic BEGIN\nNexusConnect title observation v1\n"
                 b"NexusConnect memory observation v1\nNexusConnect network observation v1\n")
        def pair(tick, state, count):
            title = "baseline" if tick == 1 else "same"
            return (f"NexusConnect heartbeat {tick}\nNexusConnect title sample tick={tick} state={title}\n"
                    f"NexusConnect memory sample tick={tick} state=unavailable\n"
                    f"NexusConnect network sample tick={tick} state={state} exports={count}\n").encode()
        first = pair(1, "module-unavailable", 0)
        second = pair(2, "exports-incomplete", 11)
        complete = begin + first + second + b"".join(
            pair(i, "exports-observed", 12) for i in range(3, 25))
        complete += b"NexusConnect returning; 24 ticks; unload NOT verified\n"
        report = pre.check_log(complete, expected_network=True)
        self.assertEqual(report["observation"], "complete-return-log")
        self.assertEqual((report["network_samples"], report["network_module_unavailable"],
                          report["network_exports_incomplete"], report["network_exports_observed"]),
                         (24, 1, 1, 22))
        self.assertEqual(pre.check_log(begin + first.rsplit(b"\n", 2)[0] + b"\n")["observation"],
                         "incomplete-log")
        for state, count in (("module-unavailable", 1), ("exports-incomplete", 12),
                             ("exports-observed", 11), ("exports-observed", 13)):
            with self.assertRaises(ValueError):
                pre.check_log(begin + pair(1, state, count))
        for invalid in (complete.replace(second, second.rsplit(b"\n", 2)[0] + b"\n"),
                        complete.replace(b"network sample tick=2", b"network sample tick=1"),
                        complete.replace(b"NexusConnect network observation v1\n", b"")):
            with self.assertRaises(ValueError):
                pre.check_log(invalid)
        with self.assertRaises(ValueError):
            pre.check_log(complete, expected_network=False)
        with self.assertRaises(ValueError):
            pre.check_log(b"NexusConnect diagnostic BEGIN\n", expected_network=True)

    def test_stamped_log(self):
        sha = "a"*40
        begin = b"NexusConnect diagnostic BEGIN\n"
        stamp = b"NexusConnect build " + sha.encode() + b"\n"
        title = b"NexusConnect title observation v1\n"
        failed = b"NexusConnect delay failed after 0 ticks\nNexusConnect returning; 0 ticks; unload NOT verified\n"
        self.assertEqual(pre.check_log(begin + stamp + title + failed, sha)["diagnostic_build"], sha)
        for data, expected in ((begin + title + failed, sha),
                               (begin + stamp + title + failed, "b"*40),
                               (begin + stamp + title + failed, None),
                               (begin + stamp + failed, sha),
                               (begin + stamp + stamp + title + failed, sha),
                               (begin + stamp.replace(b"a"*40, b"a"*39) + title + failed, sha)):
            with self.subTest(expected=expected), self.assertRaises(ValueError):
                pre.check_log(data, expected)

    def test_new_policy_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            build = "a"*40
            policy = {"policy": pre.POLICY, "upstream_source_sha256": pre.PIN_SOURCE,
                      "patched_source_sha256": pre.PATCHED_SHA,
                      "scope": "worker exits; independent loader ownership and physical unload unverified",
                      "installation_authorized": False}
            assembly = ("91442000 <run>:\n91442000:\tbl 91442040 <plugin_main>\n"
                        "91442004:\tbl 91442080 <ExTerminateThread>\n91442040 <plugin_main>:\n").encode()
            files = {"NexusConnect.xex": bytes(fixture()), "NexusConnect.elf": b"synthetic",
                     "STRUCTURE.json": json.dumps(self.image).encode(), "DISASSEMBLY.txt": assembly,
                     "SDK-RUNTIME-POLICY.json": json.dumps(policy).encode(),
                     "SDK-RUNTIME-PATCH.diff": b"synthetic patch fixture"}
            def stage():
                for name, data in files.items():
                    (root/name).write_bytes(data)
                (root/"SHA256SUMS.txt").write_text("".join(
                    f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in files.items()))
            (root/"BUILD-COMMIT.txt").write_text(build)
            (root/"XSDK-COMMIT.txt").write_text(pre.SDK_COMMIT)
            stage()
            self.assertEqual(pre.verify_package(root, build)["runtime_policy"], pre.POLICY)
            files["DISASSEMBLY.txt"] = assembly.replace(b"ExTerminateThread", b"XexUnloadImageAndExitThread")
            stage()
            with self.assertRaises(ValueError):
                pre.verify_package(root, build)

    def test_embedded_build_against_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            build = "a"*40
            (root/"BUILD-COMMIT.txt").write_text(build)
            (root/"XSDK-COMMIT.txt").write_text(pre.SDK_COMMIT)
            def package(stamped):
                xex = bytes(fixture(b"NexusConnect build " + stamped.encode() + b"\0"))
                files = {"NexusConnect.xex": xex, "NexusConnect.elf": b"synthetic",
                         "STRUCTURE.json": json.dumps(pre.inspect(xex)).encode(),
                         "DISASSEMBLY.txt": b"synthetic"}
                for name, data in files.items():
                    (root/name).write_bytes(data)
                (root/"SHA256SUMS.txt").write_text("".join(
                    f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in files.items()))
            package(build)
            self.assertEqual(pre.verify_package(root, build)["diagnostic_build"], build)
            package("b"*40)
            with self.assertRaises(ValueError):
                pre.verify_package(root, build)

    def test_package_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            build = "a" * 40
            files = {"NexusConnect.xex": bytes(fixture()), "NexusConnect.elf": b"synthetic fixture",
                     "STRUCTURE.json": json.dumps(self.image).encode(), "DISASSEMBLY.txt": b"synthetic fixture"}
            for name, data in files.items():
                (root / name).write_bytes(data)
            manifest = "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in files.items())
            (root/"SHA256SUMS.txt").write_text(manifest)
            (root/"BUILD-COMMIT.txt").write_text(build)
            (root/"XSDK-COMMIT.txt").write_text(pre.SDK_COMMIT)
            self.assertEqual(pre.verify_package(root, build)["sha256"], self.image["sha256"])
            self.assertIn("legacy", pre.verify_package(root, build)["runtime_policy"])
            with self.assertRaises(ValueError):
                pre.verify_package(root, "b"*40)
            (root/"NexusConnect.elf").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                pre.verify_package(root, build)
            (root/"SHA256SUMS.txt").write_text(manifest+f"{'0'*64}  ../other\n")
            with self.assertRaises(ValueError):
                pre.verify_package(root, build)


if __name__ == "__main__":
    unittest.main()
