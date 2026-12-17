"""Solver tests: hard rules always hold, impossible inputs are explained,
re-plan moves as few guests as possible."""
import copy
import json
import os
import random
import sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from common.models import Event, Guest, Table  # noqa: E402
from common.validation import validate_event  # noqa: E402
from solver import replan, solve  # noqa: E402

SAMPLES = os.path.join(os.path.dirname(__file__), "..", "..", "samples")


def load_sample(n):
    with open(os.path.join(SAMPLES, f"guests_{n}.csv"), "rb") as f:
        csv_bytes = f.read()
    with open(os.path.join(SAMPLES, f"tables_{n}.json"), encoding="utf-8") as f:
        tables = json.load(f)
    result = validate_event("E1", "Sample wedding", csv_bytes, tables)
    assert result.ok, result.to_dict()
    return result.data


def assert_hard_rules(event, assignment, pinned=None):
    """Independent check of every hard rule, not using solver code."""
    guests = {g.guest_id: g for g in event.guests}
    tables = {t.table_id: t for t in event.tables}
    assert set(assignment) == set(guests), "every guest must be seated exactly once"
    load = Counter(assignment.values())
    for tid, n in load.items():
        assert n <= tables[tid].capacity, f"{tid} over capacity"
    for gid, tid in assignment.items():
        g = guests[gid]
        if g.wheelchair:
            assert tables[tid].accessible, f"{g.name} not at an accessible table"
        for other in g.keep_apart:
            if other in assignment:
                assert assignment[other] != tid, f"{g.name} sits with {other}"
    for gid, tid in (pinned or {}).items():
        assert assignment[gid] == tid, f"{gid} left their pinned table"


def make_event(guests, tables):
    return Event(event_id="E", name="Test", guests=guests, tables=tables)


def tables_of(n, cap=8, warm=0, accessible=0):
    return [Table(table_id=f"T{i}", name=f"Table {i}", capacity=cap,
                  warm=i < warm, accessible=i < accessible) for i in range(n)]


def link(a, b):
    a.keep_apart.append(b.guest_id)
    b.keep_apart.append(a.guest_id)


# ------------------------------------------------------------ samples

def test_samples_solve_and_follow_every_rule():
    for n in (30, 120, 400):
        event = load_sample(n)
        r = solve(event)
        assert r.ok, r.reasons
        assert_hard_rules(event, r.assignment)
        assert r.stats["seconds"] < 20


def test_elders_get_warm_tables_when_there_is_room():
    event = load_sample(400)
    r = solve(event)
    warm_seats = sum(t.capacity for t in event.tables if t.warm)
    elders = sum(g.elderly for g in event.guests)
    assert elders <= warm_seats
    assert r.score["elders_not_warm"] == 0


def test_same_input_same_plan():
    event = load_sample(120)
    a = solve(event, seed=3, iterations=20_000)
    b = solve(event, seed=3, iterations=20_000)
    assert a.assignment == b.assignment


# --------------------------------------------------- random property test

def test_random_events_always_follow_hard_rules():
    rng = random.Random(42)
    for case in range(60):
        n_tables = rng.randint(2, 15)
        cap = rng.randint(4, 10)
        tables = tables_of(n_tables, cap, warm=rng.randint(0, n_tables),
                           accessible=rng.randint(1, n_tables))
        acc_seats = sum(t.capacity for t in tables if t.accessible)
        n_guests = rng.randint(1, n_tables * cap)
        guests = []
        for i in range(n_guests):
            guests.append(Guest(
                guest_id=f"G{i}", name=f"Guest {i}",
                group=f"F{rng.randint(0, max(1, n_guests // 4))}",
                elderly=rng.random() < 0.2,
                wheelchair=sum(g.wheelchair for g in guests) < acc_seats and rng.random() < 0.05,
                preferred_location=rng.choice(["", "", "indoor"])))
        for _ in range(rng.randint(0, n_guests // 5)):
            a, b = rng.sample(guests, 2) if n_guests > 1 else (None, None)
            if a and b.guest_id not in a.keep_apart:
                link(a, b)
        event = make_event(guests, tables)
        r = solve(event, seed=case, iterations=8_000)
        if r.ok:
            assert_hard_rules(event, r.assignment)
        else:
            assert r.reasons, f"case {case}: infeasible without a reason"


# ------------------------------------------------------ impossible inputs

def test_more_guests_than_seats():
    guests = [Guest(guest_id=f"G{i}", name=f"G{i}") for i in range(17)]
    r = solve(make_event(guests, tables_of(2, 8)))
    assert not r.ok and "1 seats short" in r.reasons[0]


def test_more_wheelchair_users_than_accessible_seats():
    guests = [Guest(guest_id=f"G{i}", name=f"G{i}", wheelchair=True) for i in range(5)]
    r = solve(make_event(guests, tables_of(3, 4, accessible=1)))
    assert not r.ok and "accessible seats short" in " ".join(r.reasons)


def test_too_many_guests_who_must_all_be_apart():
    guests = [Guest(guest_id=f"G{i}", name=f"Uncle {i}") for i in range(4)]
    for i in range(4):
        for j in range(i + 1, 4):
            link(guests[i], guests[j])
    r = solve(make_event(guests, tables_of(3, 8)))
    assert not r.ok
    assert "4 guests must all be kept apart" in " ".join(r.reasons)


def test_pinned_conflicts_are_reported():
    a = Guest(guest_id="A", name="Mohan", wheelchair=True)
    b = Guest(guest_id="B", name="Sohan")
    c = Guest(guest_id="C", name="Rohan")
    link(b, c)
    r = solve(make_event([a, b, c], tables_of(2, 4, accessible=1)),
              pinned={"A": "T1", "B": "T0", "C": "T0"})
    text = " ".join(r.reasons)
    assert not r.ok
    assert "not accessible" in text and "pinned to the same table" in text


def test_family_with_an_internal_feud_is_split():
    fam = [Guest(guest_id=f"G{i}", name=f"Sharma {i}", group="Sharma") for i in range(4)]
    link(fam[0], fam[1])
    event = make_event(fam, tables_of(2, 8))
    r = solve(event)
    assert r.ok
    assert_hard_rules(event, r.assignment)


def test_no_guests():
    r = solve(make_event([], tables_of(2)))
    assert r.ok and r.assignment == {}


# ------------------------------------------------------------- pinned

def test_pinned_guests_never_move():
    event = load_sample(120)
    calm = [g for g in event.guests if not g.wheelchair and not g.keep_apart]
    pinned = {calm[0].guest_id: event.tables[3].table_id,
              calm[1].guest_id: event.tables[3].table_id}
    r = solve(event, pinned=pinned)
    assert r.ok
    assert_hard_rules(event, r.assignment, pinned)


# -------------------------------------------------------------- re-plan

def test_late_family_moves_few_guests():
    event = load_sample(400)
    first = solve(event)
    later = copy.deepcopy(event)
    for i in range(6):
        later.guests.append(Guest(guest_id=f"N{i}", name=f"Late {i}",
                                  group="Late family", elderly=i == 0))
    r = replan(later, first.assignment)
    assert r.ok, r.reasons
    assert_hard_rules(later, r.assignment)
    assert r.score["guests_moved"] <= 10
    assert all(f"N{i}" in r.assignment for i in range(6))


def test_late_rsvp_when_hall_is_full():
    event = load_sample(400)
    first = solve(event)
    later = copy.deepcopy(event)
    spare = sum(t.capacity for t in event.tables) - len(event.guests)
    for i in range(spare + 2):
        later.guests.append(Guest(guest_id=f"N{i}", name=f"Late {i}"))
    r = replan(later, first.assignment)
    assert not r.ok and "2 seats short" in r.reasons[0]


def test_cancellation_moves_nobody():
    event = load_sample(120)
    first = solve(event)
    later = copy.deepcopy(event)
    gone = later.guests.pop(5).guest_id
    r = replan(later, first.assignment)
    assert r.ok and gone not in r.assignment
    assert r.score["guests_moved"] == 0


def test_new_feud_is_fixed_with_few_moves():
    event = load_sample(120)
    first = solve(event)
    by_table = {}
    for gid, tid in first.assignment.items():
        by_table.setdefault(tid, []).append(gid)
    a_id, b_id = next(v[:2] for v in by_table.values() if len(v) >= 2)
    later = copy.deepcopy(event)
    guests = {g.guest_id: g for g in later.guests}
    link(guests[a_id], guests[b_id])
    r = replan(later, first.assignment)
    assert r.ok
    assert_hard_rules(later, r.assignment)
    assert 1 <= r.score["guests_moved"] <= 3


def test_replan_with_unchanged_input_moves_nobody():
    event = load_sample(120)
    first = solve(event)
    r = replan(event, first.assignment)
    assert r.ok and r.score["guests_moved"] == 0
