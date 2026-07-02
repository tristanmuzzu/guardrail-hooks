#!/usr/bin/env python3
"""UserPromptSubmit hook: nudge quality gates on design/build prompts.

Two nudges, one process:
  1. production-grade nudge  - prompt contains planning/design/build verbs
  2. change-isolation nudge  - prompt pairs a change verb with a work surface

A shared opt-out suppresses BOTH on meta/config/audit/throwaway prompts, so
"review my hooks" or "quick spike" never gets nagged. Regex-based and not
scope-aware by design: the injected reminder tells the model to verify scope
before invoking anything heavy. Silent-fails; never blocks a prompt.

Pairs well with the engineering-gates skills (architecture-quality +
production-grade-engineering), but the reminder text stands alone.
"""
import json
import re
import sys

OPT_OUT = re.compile(
    r"(?i)("
    r"quick\s+prototype|prototype\s+only|just\s+a\s+(?:prototype|sketch|hack|demo|toy|spike|script|test)|"
    r"one[-\s]?off|throwaway|spike|experiment(?:al)?|toy\s+(?:script|example|version)|"
    r"scratch\s+(?:file|test|version|pad)|trivial\s+(?:fix|change)|one[-\s]?line\s+(?:fix|change)|hot\s*fix|"
    r"quick\s+(?:fix|patch|change|edit)|small\s+typo|fix\s+typo|rename\s+a\s+(?:variable|function|file)|"
    r"claude\.?md|AGENTS\.md|MEMORY\.md|settings\.json|\.claude[/\\]|"
    r"\b(?:hook|trigger|regex|skill|plugin|mcp\s+server|memory\s+(?:file|index|entry)|cron|routine|statusline)\b|"
    r"\b(?:brainstorm|ideate|discuss|deliberate)\b|let(?:\s|['’])s\s+(?:think|talk|chat|ideate|brainstorm|discuss)|"
    r"what\s+(?:do\s+you\s+think|are\s+your\s+thoughts|should\s+we\s+do)|"
    r"\b(?:audit|introspect|inspect|investigate|analy[sz]e|review|examine)\b\s+(?:the\s+|my\s+|our\s+|this\s+)?"
    r"(?:current|existing|installed|running|state|config|setup|memory|claude|setting|skill|hook|plugin|mcp|harness|codebase|architecture)|"
    r"is\s+there\s+anything|anything\s+(?:we|you)\s+can\s+do|token\s+(?:cost|usage|spend)|usage\s+limit|rate\s+limit|context\s+window|claude\s+code|harness"
    r")"
)

PLANNING = re.compile(
    r"(?i)\b("
    r"plan(?:ning)?|design(?:ing)?|architect(?:ure|ing)?|implement(?:ing)?|build(?:ing)?(?:\s+out)?|spec(?:\s+out)?|"
    r"refactor(?:ing)?|redesign|re-?architect|re-?design|"
    r"new\s+(?:feature|service|system|module|api|endpoint|component|integration|product)|"
    r"add(?:ing)?(?:\s+a)?\s+(?:feature|service|system|module|api|endpoint|component|integration)|"
    r"create\s+(?:a\s+|the\s+|new\s+)?(?:feature|service|system|module|api|endpoint|component|integration|product)|"
    r"scaffold(?:ing)?|set\s+up\s+(?:a\s+)?(?:service|system|module|pipeline)|migration|schema\s+(?:change|design|update)"
    r")\b"
)

CHANGE_VERB = re.compile(
    r"(?i)\b(fix(?:ing)?|change|changing|update|updating|modify|modifying|edit|editing|"
    r"implement(?:ing)?|build(?:ing)?|add(?:ing)?|remove|removing|delete|deleting|refactor(?:ing)?|"
    r"rewrite|rewriting|replace|replacing|integrate|integrating|wire|wiring|connect|connecting|"
    r"ship|shipping|deploy(?:ing)?|adjust(?:ing)?)\b"
)

SURFACE = re.compile(
    r"(?i)\b(code|repo|repository|project|workspace|feature|bug|file|script|service|"
    r"module|api|endpoint|component|test|migration|schema|config|behavior|flow|app|bot|pipeline)\b"
)

PRODUCTION_GRADE_NUDGE = """\
[auto-trigger: production-grade nudge]

Non-trivial design/build prompt detected. Before any plan or code, run your
lightweight architecture gate (ownership, boundaries, contracts, reversibility,
regression safety). Escalate to a full forced-answer checklist when the change
is hard to reverse: schema, public API, migration, auth/security boundary,
data isolation, deploy/config, new service, broad cross-module refactor.
Every checklist item answered or "N/A because <reason>".
Skip ONLY if the user framed this as throwaway/trivial -- state skip + reason."""

CHANGE_ISOLATION_NUDGE = """\
[auto-trigger: change-isolation nudge]

Edit/build request detected. Before editing, state a small change contract:
in-scope surfaces, adjacent behavior that must stay unchanged, existing
boundary/API to plug into, verification covering new AND preserved behavior.
Keep the diff scoped -- pause and explain if unrelated surfaces become
necessary. At the end report: changed, unchanged-but-checked, evidence,
residual risk."""


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0

    prompt = payload.get("prompt") or ""
    if not prompt.strip() or OPT_OUT.search(prompt):
        return 0

    messages = []
    if PLANNING.search(prompt):
        messages.append(PRODUCTION_GRADE_NUDGE)
    if CHANGE_VERB.search(prompt) and SURFACE.search(prompt):
        messages.append(CHANGE_ISOLATION_NUDGE)

    if not messages:
        return 0

    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": "\n\n".join(messages),
        }
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
