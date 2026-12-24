# Team Operations Agents

Why did a task disappear from a sprint report? The consultant explains the reporting rules. When the rule itself is broken, the technician reproduces the defect and proposes a Python patch for review.

[![Consultant and Junior Dev investigate a sprint report and rehearse a fix](docs/operations.gif)](docs/operations.gif)

*Illustrated workflow · 110 seconds. Junior Dev is the technician in the animation.*

## Try a repair

Python 3.10+ and the standard library are enough. No credentials or external services.

```sh
python agents.py FIX-042
python -m unittest -v
```

The last day of a sprint is missing. Inspect the failing case and the proposed diff. To rehearse the release, run the approval command printed by the demo. Append `--fail-smoke` to trigger rollback. Each invocation starts a disposable environment.

| Ticket | Reproduction |
| --- | --- |
| FIX-042 | Day 14 is excluded from a 14-day sprint. |
| FIX-043 | Reimporting a task doubles its contribution. |
| FIX-044 | An unavailable source produces a misleading zero. |
| FIX-045 | The first day is excluded. |

## How it works

The read-only consultant distinguishes unavailable data, restricted access, dates outside a sprint and a real count of zero. It never ranks employees.

The technician searches a small set of code edits in an isolated working copy. A candidate must pass six checks and a separate review over 216 combinations of source availability, permission, date and task history. The approval digest binds the ticket, original source and patch. The release step checks for drift, replaces a local file, verifies the result and restores the original if verification fails.

The fixture generator introduces known defects. The repair search receives the broken source and uses test outcomes to select an edit. Unsupported repairs go to a developer. The digest identifies a patch and does not authenticate a reviewer.

## Scope

This offline example demonstrates junior-level debugging on synthetic Python fixtures. It uses deterministic edits and automated review. It does not generate arbitrary features or deploy to a production system. Only run the built-in fixtures. Temporary directories are not a security sandbox.

[Related project: team reporting and controlled changes](https://github.com/DamnThatStrachatella/team-operations-platform)
