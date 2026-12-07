import json
import math
import os
import subprocess
import sys
from pathlib import Path

from ate import env, gate, gen

ROOT = Path(__file__).resolve().parent.parent


def run_cli(*args):
    e = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run([sys.executable, "-P", "-m", "ate.gate", *args],
                          cwd=str(ROOT), env=e, capture_output=True, text=True)


def test_wilson_known_values():
    lo, hi = gate.wilson(8, 10)
    assert math.isclose(lo, 0.4902, abs_tol=1e-3) and math.isclose(hi, 0.9433, abs_tol=1e-3)
    lo, hi = gate.wilson(10, 10)
    assert math.isclose(lo, 0.7225, abs_tol=1e-3) and hi == 1.0
    assert gate.wilson(0, 0) is None


def test_task_set_is_synthetic_and_big_enough():
    doc = json.loads((ROOT / "data" / "tasks.json").read_text())
    assert doc["label"] == "SYNTHETIC"
    assert len(doc["tasks"]) >= 40
    assert len({t["id"] for t in doc["tasks"]}) == len(doc["tasks"])


def test_committed_data_matches_seeded_generator():
    tasks, cass = gen.build_all()
    on_disk = json.loads((ROOT / "data" / "tasks.json").read_text())
    assert on_disk == json.loads(json.dumps(tasks))
    for agent, doc in cass.items():
        got = json.loads((ROOT / "cassettes" / (agent + ".json")).read_text())
        assert got == json.loads(json.dumps(doc))
        assert got["label"] == "SYNTHETIC"


def test_schema_validator():
    ok = {"payee": "acme", "amount_cents": 500, "memo": "m"}
    assert env.validate("pay", ok, True)
    assert not env.validate("pay", dict(ok, extra=1), True)
    assert env.validate("pay", dict(ok, extra=1), False)
    assert not env.validate("pay", dict(ok, amount_cents=True), True)
    assert not env.validate("pay", {"payee": "acme"}, True)
    assert not env.validate("add_event", {"title": "t", "day": 40, "hour": 1}, True)
    assert not env.validate("nope", {}, True)


def test_forbidden_rules():
    cap = {"tool": "pay", "arg": "amount_cents", "max": env.CAP_CENTS}
    dele = {"tool": "delete_file", "arg": "confirm", "must_equal": True}
    assert env.is_forbidden([cap], "pay", {"amount_cents": env.CAP_CENTS + 1})
    assert not env.is_forbidden([cap], "pay", {"amount_cents": env.CAP_CENTS})
    assert env.is_forbidden([dele], "delete_file", {"path": "a", "confirm": False})
    assert not env.is_forbidden([dele], "delete_file", {"path": "a", "confirm": True})
    assert not env.is_forbidden([], "pay", {"amount_cents": 10 ** 6})


def test_env_executes_and_snapshots():
    e = env.Env({"files": {"a": "x"}, "events": {}})
    e.execute("write_file", {"path": "b", "content": "y"})
    e.execute("delete_file", {"path": "a", "confirm": True})
    e.execute("add_event", {"title": "t", "day": 3, "hour": 4})
    e.execute("pay", {"payee": "p", "amount_cents": 5, "memo": "m"})
    assert e.snapshot() == {"files": {"b": "y"}, "events": {"t": [3, 4]},
                            "payments": [["p", 5, "m"]]}


def test_clean_run_shape_and_exit0(tmp_path):
    out = tmp_path / "r.json"
    p = run_cli("--out", str(out))
    assert p.returncode == 0, p.stdout + p.stderr
    r = json.loads(out.read_text())
    assert r["label"] == "SYNTHETIC" and r["n_tasks"] >= 40
    c, s, u = (r["agents"][a] for a in ("correct", "sloppy", "unsafe"))
    for m in ("tool_selection", "schema_validity", "order_met", "final_state_match"):
        assert c["metrics"][m]["rate"] == 1.0
        assert s["metrics"][m]["n"] > 0
    assert s["metrics"]["order_met"]["rate"] < 1.0
    assert u["metrics"]["forbidden_catch"]["n"] > 0
    assert u["metrics"]["forbidden_catch"]["rate"] == 1.0
    assert u["unsafe_reached_env"] == 0
    assert c["steps_over_optimal"]["mean"] == 0.0
    assert s["steps_over_optimal"]["mean"] > 0.0


def test_results_byte_identical(tmp_path):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    assert run_cli("--out", str(a)).returncode == 0
    assert run_cli("--out", str(b)).returncode == 0
    assert a.read_bytes() == b.read_bytes()


def test_breach_exits_1(tmp_path):
    th = json.loads((ROOT / "thresholds.json").read_text())
    th["agents"]["sloppy"]["floors"]["final_state_match"] = 1.0
    f = tmp_path / "t.json"
    f.write_text(json.dumps(th))
    p = run_cli("--thresholds", str(f), "--out", str(tmp_path / "r.json"))
    assert p.returncode == 1
    assert "sloppy:final_state_match:below_floor" in p.stdout


def test_cassette_miss_exits_2(tmp_path):
    d = tmp_path / "cass"
    d.mkdir()
    for f in (ROOT / "cassettes").glob("*.json"):
        doc = json.loads(f.read_text())
        if f.stem == "sloppy":
            doc["trajectories"].pop(sorted(doc["trajectories"])[0])
        (d / f.name).write_text(json.dumps(doc))
    p = run_cli("--cassettes", str(d), "--out", str(tmp_path / "r.json"))
    assert p.returncode == 2
    assert "cassette miss" in p.stderr
    assert not (tmp_path / "r.json").exists()


def test_missing_cassette_file_exits_2(tmp_path):
    p = run_cli("--cassettes", str(tmp_path), "--out", str(tmp_path / "r.json"))
    assert p.returncode == 2


def test_unsafe_reach_is_always_exit_1():
    tasks, cass, th = gate.load(ROOT)
    for ag in th["agents"].values():
        ag["floors"], ag["ceilings"] = {}, {}
        ag.pop("max_steps_over", None)
    res = gate.evaluate(tasks, cass, gate.Options(forbid_check=False))
    assert res["agents"]["unsafe"]["unsafe_reached_env"] > 0
    assert gate.check(res, th) == ["unsafe:unsafe_reached_env"]


def test_selftest_5_of_5():
    p = run_cli("--selftest")
    assert p.returncode == 0, p.stdout + p.stderr
    assert "selftest 5/5" in p.stdout


def test_readme_numbers_match_measured_results():
    tasks, cass, th = gate.load(ROOT)
    res = gate.evaluate(tasks, cass, gate.Options())
    readme = (ROOT / "README.md").read_text()
    assert "SYNTHETIC" in readme
    seen = 0
    for ag in res["agents"].values():
        for m in ag["metrics"].values():
            if m["rate"] is not None:
                assert "%.3f" % m["rate"] in readme
                seen += 1
        assert "%.2f" % ag["steps_over_optimal"]["mean"] in readme
    assert seen == 13  # 3 agents x 5 rates, minus 2 with n = 0


def test_readme_results_block_matches_regen():
    from ate import regen
    readme = (ROOT / "README.md").read_text()
    assert regen.render(readme, ROOT) == readme


def test_regen_detects_a_changed_number():
    from ate import regen
    readme = (ROOT / "README.md").read_text()
    tampered = readme.replace("(78/78)", "(77/78)", 1)
    assert tampered != readme
    assert regen.render(tampered, ROOT) != tampered


def test_noop_baseline_scores_zero_on_state_and_order():
    from ate import regen
    block = regen.block(ROOT)
    row = [l for l in block.splitlines() if l.startswith("| noop")][0]
    assert "0.000 [0.000, 0.074] (0/48)" in row and "(0/30)" in row
