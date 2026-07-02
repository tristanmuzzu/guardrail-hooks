# guardrail-hooks

Three small, single-purpose guardrail hooks for [Claude Code](https://claude.com/claude-code). No framework, no config file, no 200-skill bundle — each hook does one thing, fails silently, and never blocks your work.

| Hook | Event | What it does |
|---|---|---|
| `prompt-guards.py` | UserPromptSubmit | Detects design/build prompts and injects a reminder to run a quality gate before planning or coding. A shared opt-out keeps meta-work ("review my hooks", "quick spike") nag-free. |
| `format-on-edit.py` | PostToolUse (Edit\|Write) | Auto-formats every file Claude edits using **the repo's own formatter** (env override → prettier → biome), so diffs never carry format noise and CI format checks never fail on agent code. |
| `verify-stop.py` | Stop | When the session ends, scans the uncommitted diff for TODO/FIXME markers, "temporary/for now" language, and possible hardcoded secrets — the stuff that ships when nobody takes a last look. Advisory only. |

## Install

As a plugin (wires all three automatically):

```
/plugin marketplace add tristanmuzzu/guardrail-hooks
/plugin install guardrail-hooks@guardrail-hooks
```

Or wire any single hook manually — copy it somewhere and add to `settings.json`:

```jsonc
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          { "type": "command", "command": "python /path/to/format-on-edit.py", "timeout": 20 }
        ]
      }
    ]
  }
}
```

Requires Python 3.8+ on PATH. Each hook exits 0 on every error path by design.

## Configuration

- `format-on-edit.py`: set `FORMAT_ON_EDIT_CMD` to a command template with a `{file}` placeholder to use any formatter, e.g. `FORMAT_ON_EDIT_CMD='npx oxfmt --write "{file}"'`. Without it, the hook auto-detects prettier or biome from the repo and does nothing if neither exists.
- `prompt-guards.py`: the nudge text is generic; it pairs naturally with the [engineering-gates](https://github.com/tristanmuzzu/engineering-gates) skills (a light architecture gate + a forced-answer production checklist), but works standalone.
- `verify-stop.py`: no config. Caps at 20 findings, advisory stderr output only.

## Design rules these follow

1. **A hook must never block an edit or a prompt.** Every failure path exits 0.
2. **One hook, one job.** If you don't want one, don't wire it.
3. **The repo is the authority.** The formatter hook runs *your* formatter with *your* config — it never imposes a style.
4. **Nudges are scope-blind and say so.** The injected reminders tell the model to verify the work isn't throwaway before applying heavy process.

## Origin

Extracted from a daily-driver Claude Code setup used on a production system. The prompt-guards regexes and opt-out list were tuned over weeks of real false positives — that tuning is most of the value.

MIT. PRs welcome.
