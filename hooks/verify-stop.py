#!/usr/bin/env python3
"""Stop hook: scan the working diff for things that shouldn't ship.

Runs when a session ends. Greps `git diff HEAD` (added lines only) for:
  - deferred-work markers: TODO / FIXME / XXX / HACK
  - temporary language: "temporary", "for now", "quick hack", "placeholder",
    "remove this", "revert this"
  - possible hardcoded secrets: private-key headers, AWS-style key ids,
    key=value assignments with long opaque strings, long base64 blobs

Advisory only: findings go to stderr for the model/user to review; the hook
never blocks (always exits 0). Silent no-op outside a git repo.
"""
import re
import subprocess
import sys

MAX_FINDINGS = 20

PATTERNS = [
    ("deferred-marker", re.compile(r"\b(TODO|FIXME|XXX|HACK)\b")),
    ("temporary-language", re.compile(
        r"(?i)\b(temporar(?:y|ily)|for\s+now|quick\s+hack|placeholder|remove\s+this|revert\s+this|don'?t\s+ship)\b")),
    ("possible-secret", re.compile(
        r"-----BEGIN[A-Z ]+PRIVATE KEY-----"
        r"|\bAKIA[0-9A-Z]{16}\b"
        r"|(?i)\b(api[_-]?key|secret|token|password|passwd)\b\s*[:=]\s*['\"][A-Za-z0-9+/_\-]{16,}['\"]"
        r"|['\"][A-Za-z0-9+/]{40,}={0,2}['\"]")),
]


def main() -> int:
    try:
        diff = subprocess.run(
            ["git", "diff", "HEAD", "--unified=0"],
            capture_output=True, text=True, timeout=20,
        ).stdout
    except Exception:
        return 0
    if not diff:
        return 0

    findings = []
    current_file = "?"
    for line in diff.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:]
            continue
        if not line.startswith("+") or line.startswith("+++"):
            continue
        added = line[1:]
        for label, pattern in PATTERNS:
            if pattern.search(added):
                findings.append(f"  [{label}] {current_file}: {added.strip()[:160]}")
                break
        if len(findings) >= MAX_FINDINGS:
            findings.append("  ... (truncated)")
            break

    if findings:
        sys.stderr.write(
            "verify-stop: the uncommitted diff contains lines worth a second look "
            "before calling this done:\n" + "\n".join(findings) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
