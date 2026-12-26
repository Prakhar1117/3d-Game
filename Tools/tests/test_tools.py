import base64
import tempfile
import unittest
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "Tools"))

import pack_and_sign_tool as tool
import asset_pipeline_validator as validator


class TestSecurityTools(unittest.TestCase):
    def test_safe_relative_paths(self):
        self.assertTrue(tool.is_safe_relative_path("Characters/Kai/T_Kai_Albedo.uasset"))
        self.assertFalse(tool.is_safe_relative_path("../secret.key"))
        self.assertFalse(tool.is_safe_relative_path("Mods/../../evil.dll"))
        self.assertFalse(tool.is_safe_relative_path("/etc/passwd"))
        self.assertFalse(tool.is_safe_relative_path("C:\\evil.exe"))

    def test_budget_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "data.bin"
            p.write_bytes(b"x" * 2048)
            ok, total = tool.check_budget(Path(tmp), budget_gb=50.0)
            self.assertTrue(ok)
            self.assertEqual(total, 2048)
            ok_tiny, _ = tool.check_budget(Path(tmp), budget_gb=1e-9)
            self.assertFalse(ok_tiny)

    def test_manifest_generate_verify_and_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            content = Path(tmp) / "Content"
            content.mkdir()
            (content / "a.json").write_text('{"ok":true}', encoding="utf-8")
            manifest = content / "Data" / "Manifests" / "content_manifest.sha256"
            count = tool.generate_manifest(content, manifest)
            self.assertEqual(count, 1)
            ok, _ = tool.verify_manifest(content, manifest)
            self.assertTrue(ok)

            # Tamper file -> verify must fail
            (content / "a.json").write_text('{"ok":false}', encoding="utf-8")
            ok_after, msg = tool.verify_manifest(content, manifest)
            self.assertFalse(ok_after)
            self.assertIn("mismatch", msg.lower())

    def test_mod_sandbox_blocks_executables_and_bad_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            mod = Path(tmp) / "MySkin"
            mod.mkdir()
            (mod / "meta.json").write_text('{"name":"NeonJacket"}', encoding="utf-8")
            self.assertTrue(tool.validate_mod_pack(mod)[0])

            (mod / "payload.dll").write_bytes(b"MZ")
            ok, reason = tool.validate_mod_pack(mod)
            self.assertFalse(ok)
            self.assertIn(".dll", reason)

            (mod / "payload.dll").unlink()
            (mod / "meta.json").write_text("{broken json", encoding="utf-8")
            ok_json, _ = tool.validate_mod_pack(mod)
            self.assertFalse(ok_json)

    def test_aes_key_length(self):
        raw = base64.b64decode(tool.generate_aes_key_base64())
        self.assertEqual(len(raw), 32)

    def test_cpp_security_hygiene_passes(self):
        issues = validator.scan_cpp_hygiene(REPO_ROOT / "Source")
        self.assertEqual(issues, [], msg=f"C++ hygiene issues found: {issues}")


if __name__ == "__main__":
    unittest.main()
