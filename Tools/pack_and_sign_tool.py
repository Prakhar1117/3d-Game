#!/usr/bin/env python3
"""
Nova Pulse packaging, manifest integrity, mod sandboxing, and 50 GB budget CLI tool.
Zero third-party dependencies (standard library only).
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import os
import secrets
import sys
from pathlib import Path

GIB = 1024 ** 3
MIB = 1024 ** 2
DEFAULT_BUDGET_GB = 50.0
DEFAULT_MAX_MOD_MB = 256.0
BLOCKED_MOD_EXTENSIONS = {
    ".dll", ".exe", ".bat", ".cmd", ".ps1", ".vbs", ".js", ".py", ".sh", ".msi", ".so", ".dylib"
}


def is_safe_relative_path(rel_path: str) -> bool:
    """Reject absolute paths, drive letters, null bytes, and '..' traversal segments."""
    if not rel_path or len(rel_path) > 240:
        return False
    if rel_path.startswith(("/", "\\")) or ":" in rel_path or "\x00" in rel_path:
        return False
    parts = rel_path.replace("\\", "/").split("/")
    return all(part not in ("..", ".", "") for part in parts)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def check_budget(target_dir: Path, budget_gb: float = DEFAULT_BUDGET_GB) -> tuple[bool, int]:
    """Return (within_budget, total_bytes)."""
    total = 0
    for root, _, files in os.walk(target_dir):
        for name in files:
            total += (Path(root) / name).stat().st_size
    limit = int(budget_gb * GIB)
    return total <= limit, total


def generate_manifest(content_dir: Path, output_file: Path) -> int:
    """Write deterministic SHA-256 manifest matching UNovaSecuritySubsystem parser."""
    base = content_dir.resolve()
    entries: list[str] = []
    for path in sorted(p for p in base.rglob("*") if p.is_file()):
        rel = path.relative_to(base).as_posix()
        if path.resolve() == output_file.resolve():
            continue
        if not is_safe_relative_path(rel):
            raise ValueError(f"Unsafe relative path encountered: {rel}")
        entries.append(f"{sha256_file(path)}  {rel}")

    output_file.parent.mkdir(parents=True, exist_ok=True)
    header = "# Nova Pulse Content Integrity Manifest (SHA-256)\n"
    output_file.write_text(header + "\n".join(entries) + "\n", encoding="utf-8")
    return len(entries)


def verify_manifest(content_dir: Path, manifest_file: Path) -> tuple[bool, str]:
    """Verify every manifest entry in constant time."""
    base = content_dir.resolve()
    if not manifest_file.is_file():
        return False, "Manifest file not found."

    for raw in manifest_file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "  " not in line:
            return False, f"Malformed manifest line: {line}"
        expected_hex, rel = line.split("  ", 1)
        if not is_safe_relative_path(rel):
            return False, f"Blocked traversal path in manifest: {rel}"
        target = (base / rel).resolve()
        if not str(target).startswith(str(base)):
            return False, f"Manifest path escaped root: {rel}"
        if not target.is_file():
            return False, f"Missing file: {rel}"
        actual_hex = sha256_file(target)
        if not hmac.compare_digest(actual_hex, expected_hex.lower()):
            return False, f"SHA-256 mismatch: {rel}"
    return True, "OK"


def validate_mod_pack(mod_dir: Path, max_mb: float = DEFAULT_MAX_MOD_MB) -> tuple[bool, str]:
    """Validate a data-only mod directory against strict security rules."""
    if not mod_dir.is_dir():
        return False, "Mod directory does not exist."

    base = mod_dir.resolve()
    total_bytes = 0
    max_bytes = int(max_mb * MIB)

    for path in sorted(base.rglob("*")):
        if path.is_symlink():
            return False, f"Symlinks are forbidden inside mod packs: {path.name}"
        if not path.is_file():
            continue
        rel = path.relative_to(base).as_posix()
        if not is_safe_relative_path(rel):
            return False, f"Unsafe relative path: {rel}"
        ext = path.suffix.lower()
        if ext in BLOCKED_MOD_EXTENSIONS:
            return False, f"Blocked executable extension '{ext}' in mod: {rel}"
        if ext == ".json":
            try:
                json.loads(path.read_text(encoding="utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                return False, f"Invalid JSON in mod file {rel}: {exc}"
        total_bytes += path.stat().st_size
        if total_bytes > max_bytes:
            return False, f"Mod exceeds {max_mb} MB size cap."

    return True, "OK"


def generate_aes_key_base64() -> str:
    return base64.b64encode(secrets.token_bytes(32)).decode("ascii")


def main() -> int:
    parser = argparse.ArgumentParser(description="Nova Pulse security & packaging CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_budget = sub.add_parser("check-budget", help="Verify packaged output fits within 50 GB")
    p_budget.add_argument("directory", type=Path)
    p_budget.add_argument("--budget-gb", type=float, default=DEFAULT_BUDGET_GB)

    p_gen = sub.add_parser("generate-manifest", help="Generate SHA-256 content manifest")
    p_gen.add_argument("content_dir", type=Path)
    p_gen.add_argument("--out", type=Path, required=True)

    p_ver = sub.add_parser("verify-manifest", help="Verify SHA-256 content manifest")
    p_ver.add_argument("content_dir", type=Path)
    p_ver.add_argument("--manifest", type=Path, required=True)

    p_mod = sub.add_parser("validate-mod", help="Validate a sandboxed data-only mod pack")
    p_mod.add_argument("mod_dir", type=Path)
    p_mod.add_argument("--max-mb", type=float, default=DEFAULT_MAX_MOD_MB)

    sub.add_parser("gen-aes-key", help="Print a CSPRNG Base64 256-bit AES key for DefaultCrypto.ini")

    args = parser.parse_args()
    if args.command == "check-budget":
        ok, total = check_budget(args.directory, args.budget_gb)
        print(f"Size: {total / GIB:.3f} GiB / {args.budget_gb:.2f} GiB limit -> {'PASS' if ok else 'FAIL'}")
        return 0 if ok else 1
    if args.command == "generate-manifest":
        count = generate_manifest(args.content_dir, args.out)
        print(f"Generated manifest with {count} entries at {args.out}")
        return 0
    if args.command == "verify-manifest":
        ok, msg = verify_manifest(args.content_dir, args.manifest)
        print(f"Verify manifest: {msg}")
        return 0 if ok else 1
    if args.command == "validate-mod":
        ok, msg = validate_mod_pack(args.mod_dir, args.max_mb)
        print(f"Validate mod: {msg}")
        return 0 if ok else 1
    if args.command == "gen-aes-key":
        print(generate_aes_key_base64())
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
