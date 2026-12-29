import json
import os
import platform
import struct
import unittest

import xr

FAT_MAGIC = 0xCAFEBABE
CPU_TYPE_X86_64 = 0x01000007
CPU_TYPE_ARM64 = 0x0100000C


class TestMacosArtifacts(unittest.TestCase):
    """These checks only parse files, so they run on every platform."""

    def folder(self, subpackage):
        return os.path.join(os.path.dirname(xr.__file__), subpackage, "macos_universal")

    def test_binaries_are_universal(self):
        paths = [
            os.path.join(self.folder(sub), name)
            for sub in ("library", "api_layer")
            for name in os.listdir(self.folder(sub))
            if name.endswith((".dylib", ".so"))
        ]
        self.assertEqual(len(paths), 5)
        for path in paths:
            with self.subTest(path), open(path, "rb") as f:
                magic, count = struct.unpack(">II", f.read(8))
                self.assertEqual(magic, FAT_MAGIC)
                cpu_types = {struct.unpack(">5I", f.read(20))[0] for _ in range(count)}
                self.assertEqual(cpu_types, {CPU_TYPE_X86_64, CPU_TYPE_ARM64})

    def test_layer_manifests_name_bundled_libraries(self):
        folder = self.folder("api_layer")
        manifests = [n for n in os.listdir(folder) if n.endswith(".json")]
        self.assertEqual(len(manifests), 3)
        for name in manifests:
            with self.subTest(name), open(os.path.join(folder, name)) as f:
                library_path = json.load(f)["api_layer"]["library_path"]
                self.assertTrue(library_path.startswith("./"))
                self.assertTrue(os.path.exists(os.path.join(folder, library_path)))


@unittest.skipUnless(platform.system() == "Darwin", "macOS only")
class TestMacosPlatform(unittest.TestCase):
    def test_metal_symbols(self):
        self.assertEqual(xr.KHR_METAL_ENABLE_EXTENSION_NAME, "XR_KHR_metal_enable")
        binding = xr.GraphicsBindingMetalKHR(command_queue=1234)
        self.assertEqual(binding.command_queue, 1234)
        self.assertEqual(binding.type, xr.StructureType.GRAPHICS_BINDING_METAL_KHR)

    def test_packaged_layers_are_found(self):
        names = {p.layer_name.decode() for p in xr.enumerate_api_layer_properties()}
        self.assertIn(xr.LUNARG_core_validation_APILAYER_NAME, names)
        self.assertIn(xr.LUNARG_api_dump_APILAYER_NAME, names)


if __name__ == '__main__':
    unittest.main()
