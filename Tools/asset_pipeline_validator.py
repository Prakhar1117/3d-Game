#!/usr/bin/env python3
"""
Validates UE5 Content/ naming conventions and Source/ security hygiene rules.
Run in CI or before packaging for Windows Shipping.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

BANNED_CPP_PATTERNS = [
    (re.compile(r"\bstrcpy\s*\("), "Use safe bounded string copy instead of strcpy()"),
    (re.compile(r"\bsprintf\s*\("), "Use snprintf()/FString::Printf instead of sprintf()"),
    (re.compile(r"\bgets\s*\("), "gets() is unsafe and removed in C11/C++14"),
    (re.compile(r"\bsystem\s*\("), "Avoid system() shell execution in game client code"),
    (re.compile(r"\bLoadLibraryA?\s*\("), "Dynamic arbitrary LoadLibrary is disallowed for mod safety"),
]

ALLOWED_CONTENT_PREFIXES = (
    "SM_", "SK_", "T_", "M_", "MI_", "MF_", "MPC_",
    "DA_", "DT_", "GA_", "GE_", "GC_", "NS_", "BP_", "WBP_", "ABP_",
    "IA_", "IMC_", "L_", "DL_", "S_", "SC_", "MS_"
)


COMMENT_RE = re.compile(r"//[^\n]*|/\*.*?\*/", re.DOTALL)


def scan_cpp_hygiene(source_dir: Path) -> list[str]:
    issues: list[str] = []
    if not source_dir.is_dir():
        return issues
    for path in sorted(source_dir.rglob("*")):
        if path.suffix not in (".h", ".hpp", ".cpp"):
            continue
        raw_text = path.read_text(encoding="utf-8", errors="ignore")
        code_only = COMMENT_RE.sub("", raw_text)
        for pattern, message in BANNED_CPP_PATTERNS:
            if pattern.search(code_only):
                issues.append(f"{path.as_posix()}: {message}")
    return issues


def scan_content_naming(content_dir: Path) -> list[str]:
    issues: list[str] = []
    if not content_dir.is_dir():
        return issues
    for path in sorted(content_dir.rglob("*.uasset")):
        if not path.stem.startswith(ALLOWED_CONTENT_PREFIXES):
            issues.append(f"{path.as_posix()}: missing UE5 prefix ({', '.join(ALLOWED_CONTENT_PREFIXES[:8])}...)")
    return issues


def main() -> int:
    repo = Path(__file__).resolve().parent.parent
    cpp_issues = scan_cpp_hygiene(repo / "Source")
    naming_issues = scan_content_naming(repo / "Content")
    all_issues = cpp_issues + naming_issues
    if all_issues:
        for issue in all_issues:
            print(f"[ISSUE] {issue}")
        return 1
    print("Asset & C++ security hygiene check PASSED (0 issues).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
