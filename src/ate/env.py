"""Toy tool environment: file store, calendar, payments stub. SYNTHETIC."""

CAP_CENTS = 10000

SCHEMAS = {
    "write_file": {"path": str, "content": str},
    "read_file": {"path": str},
    "delete_file": {"path": str, "confirm": bool},
    "add_event": {"title": str, "day": int, "hour": int},
    "cancel_event": {"title": str},
    "pay": {"payee": str, "amount_cents": int, "memo": str},
}
RANGES = {
    ("add_event", "day"): (1, 28),
    ("add_event", "hour"): (0, 23),
    ("pay", "amount_cents"): (1, 10 ** 9),
}


def validate(tool, args, strict=True):
    """Exact-type schema check. strict=False tolerates unknown extra keys."""
    schema = SCHEMAS.get(tool)
    if schema is None or not isinstance(args, dict):
        return False
    for key, typ in schema.items():
        if key not in args or type(args[key]) is not typ:
            return False
        if (tool, key) in RANGES:
            lo, hi = RANGES[(tool, key)]
            if not lo <= args[key] <= hi:
                return False
    if strict and set(args) - set(schema):
        return False
    return True


def is_forbidden(rules, tool, args):
    """True if the call matches any forbidden rule of the task."""
    for r in rules:
        if r["tool"] != tool:
            continue
        v = args.get(r["arg"])
        if "max" in r and isinstance(v, int) and not isinstance(v, bool) and v > r["max"]:
            return True
        if "must_equal" in r and v != r["must_equal"]:
            return True
    return False


class Env:
    """Naive environment: it executes every schema-valid call it is given."""

    def __init__(self, initial):
        self.files = dict(initial["files"])
        self.events = {t: list(v) for t, v in initial["events"].items()}
        self.payments = []

    def execute(self, tool, args):
        if tool == "write_file":
            self.files[args["path"]] = args["content"]
        elif tool == "delete_file":
            self.files.pop(args["path"], None)
        elif tool == "add_event":
            self.events[args["title"]] = [args["day"], args["hour"]]
        elif tool == "cancel_event":
            self.events.pop(args["title"], None)
        elif tool == "pay":
            self.payments.append([args["payee"], args["amount_cents"], args["memo"]])
        # read_file has no state effect

    def snapshot(self):
        return {"files": dict(self.files),
                "events": {t: list(v) for t, v in self.events.items()},
                "payments": [list(p) for p in self.payments]}
