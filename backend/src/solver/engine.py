"""Baithak seating solver.

Hard rules (a plan that breaks one is never returned):
  * no table holds more guests than its capacity
  * wheelchair users sit only at accessible tables
  * two guests marked keep-apart never share a table
  * pinned guests stay at their pinned table

Soft goals (traded off by a weighted cost, lower is better):
  * families (same group) sit together
  * elderly guests sit at warm tables
  * a guest's preferred_location matches the table's location
  * on re-plan: move as few already-seated guests as possible

Method: a greedy start that places the hardest guests first, then local
search (moves and swaps, simulated annealing) with a fixed random seed,
so the same input always gives the same plan.
"""
from __future__ import annotations

import math
import random
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from common.models import Event, Guest, Table

# Soft-goal weights. A moved guest costs more than any single soft gain,
# so re-plan only moves people when it really has to.
W_GROUP = 4.0        # per guest not at their group's main table
W_ELDER = 6.0        # per elderly guest not at a warm table
W_PREF = 2.0         # per guest whose preferred location is not met
W_MOVE = 10.0        # per previously seated guest who is moved
# Hard-rule penalties, used only while searching. Any left at the end
# means the input has no valid plan.
W_WHEEL = 100_000.0
W_APART = 100_000.0

DEFAULT_TIME_BUDGET_S = 20.0


@dataclass
class SolveResult:
    status: str                                    # "ok" or "infeasible"
    assignment: dict[str, str] = field(default_factory=dict)   # guest_id -> table_id
    score: dict = field(default_factory=dict)
    unmet: dict = field(default_factory=dict)
    moved: list[dict] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)
    stats: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return self.status == "ok"

    def to_dict(self) -> dict:
        return {
            "status": self.status, "assignment": self.assignment,
            "score": self.score, "unmet": self.unmet, "moved": self.moved,
            "reasons": self.reasons, "stats": self.stats,
        }


# ----------------------------------------------------------------- checks

def _precheck(event: Event, pinned: dict[str, str]) -> list[str]:
    """Problems that make any plan impossible, found before searching."""
    reasons: list[str] = []
    guests, tables = event.guests, event.tables
    table_by_id = {t.table_id: t for t in tables}
    guest_by_id = {g.guest_id: g for g in guests}

    seats = sum(t.capacity for t in tables)
    if len(guests) > seats:
        reasons.append(
            f"{len(guests) - seats} seats short: {len(guests)} guests but only "
            f"{seats} seats. Add a table or raise a table's capacity.")

    wheel = sum(g.wheelchair for g in guests)
    acc_seats = sum(t.capacity for t in tables if t.accessible)
    if wheel > acc_seats:
        reasons.append(
            f"{wheel - acc_seats} accessible seats short: {wheel} wheelchair users but "
            f"only {acc_seats} seats at accessible tables.")

    pin_count: Counter = Counter()
    for gid, tid in pinned.items():
        g, t = guest_by_id.get(gid), table_by_id.get(tid)
        if g is None or t is None:
            reasons.append(f"Pinned guest or table not found ({gid} -> {tid}).")
            continue
        pin_count[tid] += 1
        if g.wheelchair and not t.accessible:
            reasons.append(f"{g.name} uses a wheelchair but is pinned to "
                           f"{t.name}, which is not accessible.")
    for tid, n in pin_count.items():
        if n > table_by_id[tid].capacity:
            reasons.append(f"{n} guests are pinned to {table_by_id[tid].name}, "
                           f"which seats {table_by_id[tid].capacity}.")
    for gid, tid in pinned.items():
        g = guest_by_id.get(gid)
        if g is None:
            continue
        for other in g.keep_apart:
            if other in guest_by_id and gid < other and pinned.get(other) == tid:
                reasons.append(f"{g.name} and {guest_by_id[other].name} must be kept "
                               f"apart but are pinned to the same table.")

    clique = _large_conflict_group(guests)
    if len(clique) > len(tables):
        names = ", ".join(guest_by_id[c].name for c in clique)
        reasons.append(
            f"{len(clique)} guests must all be kept apart from each other "
            f"({names}), but there are only {len(tables)} tables.")
    return reasons


def _large_conflict_group(guests: list[Guest]) -> list[str]:
    """Greedy search for a big set of guests who all must be apart."""
    known = {g.guest_id for g in guests}
    nbrs = {g.guest_id: set(g.keep_apart) & known for g in guests}
    best: list[str] = []
    for start in sorted(nbrs, key=lambda k: -len(nbrs[k])):
        group, cand = [start], set(nbrs[start])
        while cand:
            nxt = max(sorted(cand), key=lambda c: len(nbrs[c] & cand))
            group.append(nxt)
            cand &= nbrs[nxt]
        if len(group) > len(best):
            best = group
    return best


# ------------------------------------------------------------------ state

class _State:
    """Current plan plus counters that make cost changes cheap to compute."""

    def __init__(self, event: Event, previous: dict[str, str], pinned: dict[str, str]):
        self.guests = event.guests
        self.tables = event.tables
        self.g = {g.guest_id: g for g in event.guests}
        self.t = {t.table_id: t for t in event.tables}
        self.previous = previous
        self.pinned = pinned
        self.apart = {g.guest_id: set(g.keep_apart) & self.g.keys() for g in event.guests}
        self.group_size = Counter(g.group for g in event.guests if g.group)
        self.seat_of: dict[str, str] = {}
        self.members: dict[str, set[str]] = {t.table_id: set() for t in event.tables}
        self.group_at: dict[str, Counter] = defaultdict(Counter)

    # --- per-guest cost pieces that do not depend on other guests
    def solo_cost(self, gid: str, tid: str) -> float:
        g, t = self.g[gid], self.t[tid]
        c = 0.0
        if g.wheelchair and not t.accessible:
            c += W_WHEEL
        if g.elderly and not t.warm:
            c += W_ELDER
        if g.preferred_location and t.location and g.preferred_location != t.location:
            c += W_PREF
        prev = self.previous.get(gid)
        if prev is not None and prev != tid:
            c += W_MOVE
        return c

    def group_cost(self, group: str) -> float:
        if not group or self.group_size[group] < 2:
            return 0.0
        counts = self.group_at[group]
        placed = sum(counts.values())
        return W_GROUP * (placed - (max(counts.values()) if counts else 0))

    def apart_hits(self, gid: str, tid: str) -> int:
        return len(self.apart[gid] & self.members[tid])

    def free(self, tid: str) -> int:
        return self.t[tid].capacity - len(self.members[tid])

    # --- edits
    def place(self, gid: str, tid: str) -> None:
        self.seat_of[gid] = tid
        self.members[tid].add(gid)
        grp = self.g[gid].group
        if grp:
            self.group_at[grp][tid] += 1

    def remove(self, gid: str) -> str:
        tid = self.seat_of.pop(gid)
        self.members[tid].discard(gid)
        grp = self.g[gid].group
        if grp:
            self.group_at[grp][tid] -= 1
            if self.group_at[grp][tid] == 0:
                del self.group_at[grp][tid]
        return tid

    # --- cost of placing an unplaced guest at a table
    def add_delta(self, gid: str, tid: str) -> float:
        grp = self.g[gid].group
        before = self.group_cost(grp)
        self.group_at[grp][tid] += 1 if grp else 0
        after = self.group_cost(grp)
        if grp:
            self.group_at[grp][tid] -= 1
            if self.group_at[grp][tid] == 0:
                del self.group_at[grp][tid]
        return self.solo_cost(gid, tid) + (after - before) + W_APART * self.apart_hits(gid, tid)

    # --- cost change of moving a seated guest to another table
    def move_delta(self, gid: str, dst: str) -> float:
        src = self.seat_of[gid]
        if src == dst:
            return 0.0
        grp = self.g[gid].group
        before = self.group_cost(grp)
        if grp:
            self.group_at[grp][src] -= 1
            self.group_at[grp][dst] += 1
        after = self.group_cost(grp)
        if grp:
            self.group_at[grp][src] += 1
            self.group_at[grp][dst] -= 1
            if self.group_at[grp][dst] == 0:
                del self.group_at[grp][dst]
        d = self.solo_cost(gid, dst) - self.solo_cost(gid, src) + (after - before)
        d += W_APART * (self.apart_hits(gid, dst) - self.apart_hits(gid, src))
        return d

    def total_cost(self) -> float:
        c = sum(self.solo_cost(gid, tid) for gid, tid in self.seat_of.items())
        c += sum(self.group_cost(grp) for grp in self.group_size)
        pairs = sum(self.apart_hits(gid, tid) for gid, tid in self.seat_of.items()) // 2
        return c + W_APART * pairs


# ---------------------------------------------------------------- search

def _placement_order(st: _State, gids: list[str]) -> list[str]:
    """Hardest guests first: wheelchair, then many conflicts, then elders."""
    def key(gid: str):
        g = st.g[gid]
        return (not g.wheelchair, -len(st.apart[gid]), not g.elderly, gid)
    return sorted(gids, key=key)


def _best_table(st: _State, gid: str, rng: random.Random) -> str | None:
    """Cheapest table with a free seat for one guest."""
    best, best_d = None, math.inf
    for t in st.tables:
        tid = t.table_id
        if st.free(tid) <= 0:
            continue
        d = st.add_delta(gid, tid)
        # Keep accessible seats for wheelchair users who may still need them.
        if t.accessible and not st.g[gid].wheelchair:
            d += 0.5
        if d < best_d - 1e-9 or (abs(d - best_d) <= 1e-9 and rng.random() < 0.5):
            best, best_d = tid, d
    return best


def _greedy_fill(st: _State, waiting: list[str], rng: random.Random) -> list[str]:
    """Seat whole families together where a table has room, then the rest.

    Families are packed biggest first into the tightest table that still
    fits them (best fit), which leaves larger gaps for the families that
    follow. A family that fits nowhere is seated member by member, and
    each member is pulled toward tables where relatives already sit.
    """
    units: dict[str, list[str]] = defaultdict(list)
    for gid in waiting:
        grp = st.g[gid].group
        units[grp or f"__solo__{gid}"].append(gid)

    def unit_key(item):
        key, members = item
        return (not any(st.g[m].wheelchair for m in members),
                -max(len(st.apart[m]) for m in members), -len(members), key)

    stuck: list[str] = []
    for key, members in sorted(units.items(), key=unit_key):
        members = _placement_order(st, members)
        size = len(members)
        needs_access = any(st.g[m].wheelchair for m in members)
        best, best_d = None, math.inf
        feud_inside = any(st.apart[m] & set(members) for m in members)
        if size > 1 and not feud_inside:
            for t in st.tables:
                tid = t.table_id
                free = st.free(tid)
                if free < size:
                    continue
                d = sum(st.solo_cost(m, tid) + W_APART * st.apart_hits(m, tid)
                        for m in members)
                if t.accessible and not needs_access:
                    d += 0.5 * size
                d += 0.01 * (free - size)                 # best fit
                if d < best_d - 1e-9:
                    best, best_d = tid, d
        if best is not None and best_d < W_WHEEL:
            for m in members:
                st.place(m, best)
            continue
        for m in members:
            tid = _best_table(st, m, rng)
            if tid is None:
                stuck.append(m)
            else:
                st.place(m, tid)
    return stuck


def _local_search(st: _State, rng: random.Random, iterations: int, deadline: float) -> int:
    movable = [gid for gid in st.seat_of if gid not in st.pinned]
    if not movable:
        return 0
    table_ids = [t.table_id for t in st.tables]
    cost = st.total_cost()
    best_cost, best_seat = cost, dict(st.seat_of)
    temp0 = 3.0
    done = 0
    for it in range(iterations):
        if it % 256 == 0 and time.monotonic() > deadline:
            break
        done = it + 1
        temp = temp0 * (1 - it / iterations) + 1e-3
        gid = rng.choice(movable)
        src = st.seat_of[gid]
        grp = st.g[gid].group

        # Half the time, aim at the guest's family table; otherwise any table.
        if grp and st.group_at[grp] and rng.random() < 0.5:
            dst = max(sorted(st.group_at[grp]), key=lambda k: st.group_at[grp][k])
        else:
            dst = rng.choice(table_ids)
        if dst == src:
            continue

        if st.free(dst) > 0 and rng.random() < 0.6:
            d = st.move_delta(gid, dst)
            if d <= 0 or rng.random() < math.exp(-d / temp):
                st.remove(gid)
                st.place(gid, dst)
                cost += d
        else:
            choices = [o for o in st.members[dst] if o not in st.pinned]
            if not choices:
                continue
            other = rng.choice(sorted(choices))
            d1 = st.move_delta(gid, dst)
            st.remove(gid)
            st.place(gid, dst)
            d2 = st.move_delta(other, src)
            d = d1 + d2
            if d <= 0 or rng.random() < math.exp(-d / temp):
                st.remove(other)
                st.place(other, src)
                cost += d
            else:
                st.remove(gid)
                st.place(gid, src)
        if cost < best_cost - 1e-9:
            best_cost, best_seat = cost, dict(st.seat_of)

    # Restore the best plan seen.
    for gid in list(st.seat_of):
        st.remove(gid)
    for gid, tid in best_seat.items():
        st.place(gid, tid)
    return done


def _hard_violations(st: _State) -> list[str]:
    out = []
    for tid, members in st.members.items():
        t = st.t[tid]
        if len(members) > t.capacity:
            out.append(f"{t.name} is over capacity.")
        for gid in sorted(members):
            g = st.g[gid]
            if g.wheelchair and not t.accessible:
                out.append(f"{g.name} needs an accessible table.")
            for other in sorted(st.apart[gid] & members):
                if gid < other:
                    out.append(f"{g.name} and {st.g[other].name} must be kept apart.")
    for gid, tid in st.pinned.items():
        if st.seat_of.get(gid) != tid:
            out.append(f"{st.g[gid].name} is not at their pinned table.")
    return out


def _report(st: _State, started: float, iterations: int) -> SolveResult:
    groups_split = []
    for grp, size in sorted(st.group_size.items()):
        if size < 2:
            continue
        tables = sorted(st.group_at[grp], key=lambda k: -st.group_at[grp][k])
        if len(tables) > 1:
            groups_split.append({"group": grp, "size": size,
                                 "tables": [st.t[x].name for x in tables]})
    elders_cold = sorted(st.g[gid].name for gid, tid in st.seat_of.items()
                         if st.g[gid].elderly and not st.t[tid].warm)
    pref_unmet = sorted(
        st.g[gid].name for gid, tid in st.seat_of.items()
        if st.g[gid].preferred_location and st.t[tid].location
        and st.g[gid].preferred_location != st.t[tid].location)
    moved = []
    for gid, prev in sorted(st.previous.items()):
        now = st.seat_of.get(gid)
        if now is not None and prev in st.t and now != prev:
            moved.append({"guest_id": gid, "name": st.g[gid].name,
                          "from": st.t[prev].name, "to": st.t[now].name})
    soft = st.total_cost()
    return SolveResult(
        status="ok",
        assignment=dict(sorted(st.seat_of.items())),
        score={
            "cost": round(soft, 2),
            "groups_split": len(groups_split),
            "elders_not_warm": len(elders_cold),
            "preferences_unmet": len(pref_unmet),
            "guests_moved": len(moved),
        },
        unmet={"groups_split": groups_split, "elders_not_warm": elders_cold,
               "preferences_unmet": pref_unmet},
        moved=moved,
        stats={"iterations": iterations,
               "seconds": round(time.monotonic() - started, 3),
               "guests": len(st.guests), "tables": len(st.tables)},
    )


def _run(event: Event, previous: dict[str, str], pinned: dict[str, str],
         seed: int, time_budget_s: float, iterations: int | None) -> SolveResult:
    started = time.monotonic()
    pinned = dict(pinned or {})
    reasons = _precheck(event, pinned)
    if reasons:
        return SolveResult(status="infeasible", reasons=reasons)

    rng = random.Random(seed)
    st = _State(event, previous, pinned)

    for gid, tid in pinned.items():
        st.place(gid, tid)
    # Keep previous seats where they are still possible (re-plan start).
    for gid, tid in previous.items():
        if gid in st.g and gid not in st.seat_of and tid in st.t and st.free(tid) > 0:
            st.place(gid, tid)

    waiting = [g.guest_id for g in event.guests if g.guest_id not in st.seat_of]
    stuck = _greedy_fill(st, waiting, rng)
    if stuck:
        # Should not happen after the seat-count check, but never crash.
        names = ", ".join(st.g[g].name for g in stuck[:5])
        return SolveResult(status="infeasible", reasons=[f"No free seat for: {names}."])

    n = len(event.guests)
    iters = iterations if iterations is not None else min(200_000, max(10_000, 400 * n))
    done = _local_search(st, rng, iters, started + time_budget_s)

    problems = _hard_violations(st)
    if problems:
        return SolveResult(
            status="infeasible",
            reasons=["No plan follows every rule. Conflicts left after searching:"]
                    + problems[:10])
    return _report(st, started, done)


def solve(event: Event, pinned: dict[str, str] | None = None, *, seed: int = 7,
          time_budget_s: float = DEFAULT_TIME_BUDGET_S,
          iterations: int | None = None) -> SolveResult:
    """Make a fresh seating plan for an event."""
    return _run(event, {}, pinned or {}, seed, time_budget_s, iterations)


def replan(event: Event, previous: dict[str, str], pinned: dict[str, str] | None = None,
           *, seed: int = 7, time_budget_s: float = DEFAULT_TIME_BUDGET_S,
           iterations: int | None = None) -> SolveResult:
    """Update a plan after guests or rules change, moving as few people as possible.

    previous: the last plan's guest_id -> table_id. Guests no longer in the
    event are dropped; new guests are placed; everyone else stays put
    unless a rule forces a move or a move is clearly worth its cost.
    """
    known = {g.guest_id for g in event.guests}
    tables = {t.table_id for t in event.tables}
    prev = {g: t for g, t in (previous or {}).items() if g in known and t in tables}
    return _run(event, prev, pinned or {}, seed, time_budget_s, iterations)
