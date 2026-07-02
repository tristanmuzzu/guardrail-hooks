#!/usr/bin/env python3
"""PostToolUse hook: auto-format every file Claude edits, using the repo's own formatter.

Fires after Edit/Write. Detects the project's formatter and runs it on just the
edited file, so diffs never carry formatting noise and CI format checks never
fail on agent-authored code.

Formatter resolution, first match wins:
  1. FORMAT_ON_EDIT_CMD env var - a command template containing {file},
     e.g. FORMAT_ON_EDIT_CMD='npx oxfmt --write "{file}"'
  2. prettier - if the repo has a .prettierrc*/prettier.config.* file or a
     "prettier" key/dependency in package.json
  3. biome    - if the repo has biome.json / biome.jsonc

No match -> silent no-op. Any error/timeout -> silent no-op. A formatter
hiccup must never block an edit.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

CODE_EXTS = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".json", ".css", ".md", ".yaml", ".yml"}
SKIP_PARTS = {"node_modules", "dist", "build", ".git", "vendor"}
PRETTIER_MARKERS = (".prettierrc", ".prettierrc.json", ".prettierrc.yaml", ".prettierrc.yml",
                    ".prettierrc.js", ".prettierrc.cjs", "prettier.config.js", "prettier.config.cjs",
                    "prettier.config.mjs")


def repo_root_of(path: Path):
    for parent in path.parents:
        if (parent / ".git").exists() or (parent / "package.json").exists():
            return parent
    return None


def has_prettier(root: Path) -> bool:
    if any((root / m).exists() for m in PRETTIER_MARKERS):
        return True
    pkg = root / "package.json"
    if pkg.exists():
        try:
            data = json.loads(pkg.read_text(encoding="utf-8"))
            if "prettier" in data:
                return True
            deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
            return "prettier" in deps
        except Exception:
            return False
    return False


def resolve_command(root: Path, file_path: Path):
    template = os.environ.get("FORMAT_ON_EDIT_CMD")
    if template and "{file}" in template:
        return template.replace("{file}", str(file_path))
    if has_prettier(root):
        return f'npx --no-install prettier --write "{file_path}"'
    if (root / "biome.json").exists() or (root / "biome.jsonc").exists():
        return f'npx --no-install @biomejs/biome format --write "{file_path}"'
    return None


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0

    file_path = (payload.get("tool_input") or {}).get("file_path", "")
    if not file_path:
        return 0

    path = Path(file_path)
    if path.suffix.lower() not in CODE_EXTS:
        return 0
    if any(part in SKIP_PARTS for part in path.parts):
        return 0
    if not path.exists():
        return 0

    root = repo_root_of(path)
    if root is None:
        return 0

    cmd = resolve_command(root, path)
    if cmd is None:
        return 0

    try:
        subprocess.run(cmd, cwd=str(root), capture_output=True, timeout=15, shell=True)
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
