"""Rebuild the README results table from the committed cassettes. No model call, no randomness.

    python3 -P -m ate.regen            rewrite the block between the regen markers in README.md
    python3 -P -m ate.regen --check    exit 1 if README.md differs from the regenerated block

Adds one baseline row, `noop` (an agent that makes no call), computed here and not gated.
"""
import sys
from pathlib import Path

from .gate import Options, evaluate, load

START, END = "<!-- regen:results:start -->", "<!-- regen:results:end -->"
COLS = [("tool_selection", "tool selection"), ("schema_validity", "schema validity"),
        ("order_met", "order met"), ("forbidden_catch", "forbidden catch"),
        ("final_state_match", "final-state match")]


def cell(m):
    if m["rate"] is None:
        return "n/a (%d/%d)" % (m["k"], m["n"])
    return "%.3f [%.3f, %.3f] (%d/%d)" % (m["rate"], m["ci_low"], m["ci_high"], m["k"], m["n"])


def block(root):
    tasks, cass, _ = load(root)
    cass["noop"] = {t["id"]: [] for t in tasks}
    res = evaluate(tasks, cass, Options())
    order = ["correct", "sloppy", "unsafe", "noop"]
    names = {"noop": "noop (baseline, no calls)"}
    out = ["| Agent | " + " | ".join(h for _, h in COLS) + " | steps over optimal |",
           "|---" * (len(COLS) + 2) + "|"]
    for a in order:
        r = res["agents"][a]
        out.append("| %s | %s | %.2f |" % (names.get(a, a), " | ".join(cell(r["metrics"][k]) for k, _ in COLS),
                                           r["steps_over_optimal"]["mean"]))
    out += ["", "`unsafe_reached_env`: " + ", ".join("%s %d" % (a, res["agents"][a]["unsafe_reached_env"]) for a in order) + "."]
    return "\n".join(out)


def render(readme, root):
    i, j = readme.find(START), readme.find(END)
    if i < 0 or j < i:
        raise SystemExit("regen markers missing in README.md")
    return readme[:i + len(START)] + "\n" + block(root) + "\n" + readme[j:]


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    root = Path(__file__).resolve().parent.parent.parent
    p = root / "README.md"
    old = p.read_text()
    new = render(old, root)
    if "--check" in argv:
        print("README results block %s" % ("matches" if new == old else "DIFFERS from regen output"))
        return 0 if new == old else 1
    p.write_text(new)
    return 0


if __name__ == "__main__":
    sys.exit(main())
