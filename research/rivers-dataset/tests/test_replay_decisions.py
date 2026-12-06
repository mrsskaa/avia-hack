"""Changing the future discharge can change outcomes, never the chosen actions."""
from datetime import date
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def load_replay(name):
    spec = spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_yana_funding_and_reservations_independent_of_future_passage(monkeypatch):
    replay = load_replay("replay_yana_indigirka_2026")
    dates = {river: {"watch": date(2026, 8, 30)} for river in replay.LOG["rivers"]}
    def run(outcome):
        monkeypatch.setattr(replay, "passes", lambda river, day: outcome)
        rows, total, _ = replay.with_module(replay.LOG["scenarios"]["base"], dates)
        return [(r["id"], r["funded_t"], r["reserved_t"], r["departure"]) for r in rows], total
    dry, wet = run(False), run(True)
    assert dry[0] == wet[0] and dry[1] > wet[1]


def test_tura_dispatch_and_reservations_independent_of_future_passage(monkeypatch):
    replay = load_replay("replay_tura_2026")
    def run(outcome):
        monkeypatch.setattr(replay, "passes", lambda day: outcome)
        _, rows, total = replay.with_module(replay.LOG["scenarios"]["base"])
        return [(r["id"], r["moved_t"], r["reserved_t"], r["new_departure"]) for r in rows], total
    dry, wet = run(False), run(True)
    assert dry[0] == wet[0] and dry[1] > wet[1]
