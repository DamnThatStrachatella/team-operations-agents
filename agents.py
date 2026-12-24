"""A read-only consultant and a test-guided junior repair agent."""
import argparse
import difflib
import hashlib
import itertools
import json
import tempfile
from pathlib import Path

BASE = """def report(available, allowed, day, tasks):
    if not allowed:
        return 'restricted'
    if not available:
        return 'unknown'
    if day < 1 or day > 14:
        return 'outside'
    return len(set(tasks))
"""

# Synthetic bug injection is separate from the repair algorithm.
TICKETS = {
    "FIX-042": ("day > 14", "day >= 14"),
    "FIX-043": ("set(tasks)", "tasks"),
    "FIX-044": ("'unknown'", "0"),
    "FIX-045": ("day < 1", "day <= 1"),
}
PROBES = [
    ("missing source", (False, True, 4, []), "unknown"),
    ("visibility", (True, False, 4, [1]), "restricted"),
    ("first day", (True, True, 1, []), 0),
    ("last day", (True, True, 14, [1]), 1),
    ("after sprint", (True, True, 15, [1]), "outside"),
    ("duplicate import", (True, True, 4, [1, 1]), 1),
]


def consultant(available, allowed, day, tasks):
    if not allowed:
        return "Access restricted. Ask the report owner to check membership."
    if not available:
        return "Source unavailable. Status unknown. Retry after sync."
    if not 1 <= day <= 14:
        return "Outside the sprint. Check the reporting period."
    return f"{len(set(tasks))} distinct tasks in the sprint."


def load(source):
    # Only internally generated fixture code. Never load a user-supplied patch.
    scope = {"__builtins__": {"len": len, "set": set}}
    exec(compile(source, "report.py", "exec"), scope)
    return scope["report"]


def failures(source):
    fn = load(source)
    return [name for name, args, expected in PROBES if fn(*args) != expected]


def audit(source):
    """Independent checks over a wider domain than the six repro cases."""
    fn = load(source)
    for available, allowed, day, items in itertools.product(
            (False, True), (False, True), range(-1, 17), ([], [3], [3, 5, 3])):
        if not allowed:
            expected = "restricted"
        elif not available:
            expected = "unknown"
        elif day not in range(1, 15):
            expected = "outside"
        else:
            expected = len(dict.fromkeys(items))
        if fn(available, allowed, day, items) != expected:
            return False
    return True


def candidates(source):
    # Search one edit at a time without consulting a ticket ID or reference diff.
    for old, new in [(">=", ">"), ("<=", "<"), ("len(tasks)", "len(set(tasks))"),
                     ("return 0", "return 'unknown'"), ("return 0", "return 'restricted'")]:
        if source.count(old) == 1:
            yield source.replace(old, new)


def digest(*parts):
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


def prepare(source, ticket):
    failed = failures(source)
    if not failed:
        return None
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "report.py"
        for candidate in candidates(source):
            work.write_text(candidate, encoding="utf8")
            patch = work.read_text(encoding="utf8")
            if not failures(patch) and audit(patch):
                return patch, digest(ticket, source, patch)
    return None


def release(root, ticket, original, approved, smoke=audit):
    """Local trial only. Rebuild the patch from trusted inputs at approval time."""
    if ticket not in TICKETS or original != BASE.replace(*TICKETS[ticket]):
        return "unsupported"
    proposal = prepare(original, ticket)
    live = root / "report.py"
    if not proposal or proposal[1] != approved:
        return "approval required"
    patch = proposal[0]
    if live.read_text(encoding="utf8") != original:
        return "context changed"
    trial = root / "trial.py"
    trial.write_text(patch, encoding="utf8")
    trial.replace(live)
    try:
        if live.read_text(encoding="utf8") == patch and smoke(patch):
            return "verified"
    except Exception:
        pass
    trial.write_text(original, encoding="utf8")
    trial.replace(live)
    if live.read_text(encoding="utf8") != original:
        raise RuntimeError("rollback failed")
    return "rolled back"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("ticket", choices=TICKETS, nargs="?", default="FIX-042")
    parser.add_argument("--approve")
    parser.add_argument("--fail-smoke", action="store_true")
    args = parser.parse_args()
    print("Consultant:", consultant(False, True, 4, []))
    src = BASE.replace(*TICKETS[args.ticket])
    print(args.ticket, "Reproduced:", failures(src))
    plan = prepare(src, args.ticket)
    if plan is None:
        print("Escalate to developer")
        return
    patch, key = plan
    print("".join(difflib.unified_diff(src.splitlines(True), patch.splitlines(True),
                                      "original/report.py", "candidate/report.py")))
    print("6 checks passed. Independent review passed.")
    if not args.approve:
        print("If approved, run: python agents.py", args.ticket, "--approve", key)
        return
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "report.py").write_text(src, encoding="utf8")
        print(release(root, args.ticket, src, args.approve,
                      (lambda _: False) if args.fail_smoke else audit))


if __name__ == "__main__":
    main()
