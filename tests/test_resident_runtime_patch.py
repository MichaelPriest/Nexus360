import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import patch_resident_runtime as runtime

# Minimal artificial anchors, not an executable runtime.
SYNTHETIC = """_Static_assert(offsetof(LDR_DATA_TABLE_ENTRY, load_count) == 0x40, "test");
static HANDLE plugin_module;
// Guards the log
static uint32_t run(void *context)
{
    entry->load_count = 1;
    XexUnloadImageAndExitThread(plugin_module, 0);
}
uint32_t xsdk_plugin_entry(HANDLE module, uint32_t reason, void *reserved)
{
\tplugin_module = module;
    make((void *)run, NULL, flags);
}
"""


class RuntimePatch(unittest.TestCase):
    def test_reject_unpinned_source(self):
        with self.assertRaises(ValueError):
            runtime.patch(SYNTHETIC.encode())

    def test_transform_anchors(self):
        result = runtime.transform(SYNTHETIC)
        self.assertIn("ExTerminateThread(0);", result)
        self.assertIn("__atomic_exchange_n", result)
        self.assertIn("(void *)(uintptr_t)module", result)
        for value in ("load_count", "XexUnloadImageAndExitThread", "plugin_module"):
            self.assertNotIn(value, result)
        for invalid in (SYNTHETIC.replace("entry->load_count = 1;", ""),
                        SYNTHETIC.replace("plugin_module = module;", "changed = module;")):
            with self.assertRaises(ValueError):
                runtime.transform(invalid)

    def test_linked_worker_guard(self):
        text = ("91442000 <run>:\n"
                "91442000:\t48 00 00 01\tbl 91442040 <plugin_main>\n"
                "91442004:\t48 00 00 01\tbl 91442080 <ExTerminateThread>\n"
                "91442040 <plugin_main>:\n")
        runtime.verify_assembly(text)
        for invalid in (text.replace("ExTerminateThread", "XexUnloadImageAndExitThread"),
                        text.replace("plugin_main", "other"), text+ "XexUnloadImageAndExitThread",
                        text.replace("<run>", "<other>")):
            with self.assertRaises(ValueError):
                runtime.verify_assembly(invalid)


if __name__ == "__main__":
    unittest.main()
