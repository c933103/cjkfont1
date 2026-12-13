"""Reject a bad partition as a unit, even when only one half will be used."""

from collections import Counter
from families import repair

# The leftmost sweep in a right-hand 川 can fall inside the neighbour's box.
# Require all three tall contours in order. Ambiguous or partial repairs abstain.
RIVER = (
    ((275, 670), (-120, -18), (470, 790), (715, 880)),
    ((575, 800), (-15, 115), (620, 850), (680, 830)),
    ((780, 940), (-120, -18), (865, 995), (720, 880)),
)


def signature(p):
    return (len(p.contours), p.islands, p.holes)


def consensus(pool, blocked):
    rules = {}
    for role, items in pool.items():
        seen = set()
        counts = Counter()
        for p in items:
            if p.cp in blocked or p.gid in seen or p.ids in seen:
                continue
            counts[signature(p)] += 1
            seen.update((p.gid, p.ids))
        n = sum(counts.values())
        if n >= 6 and 2 * max(counts.values()) > n:
            rules[role] = {k for k, v in counts.items() if 6 * v >= n}
    return rules


def valid(role, p, rules):
    if role == ("⿰", 1, "川") and signature(p) != (3, 3, 0):
        return False
    if role == ("⿰", 0, "亻") and signature(p) != (2, 1, 0):
        return False
    return role not in rules or signature(p) in rules[role]


def guard(native, pool, rules):
    changes = {}
    for p in pool.get(("⿰", 1, "川"), ()):
        alt = repair(native, p, RIVER)
        if alt is not None:
            changes[p.cp] = alt
    groups = {
        role: [
            changes[p.cp][p.side] if p.cp in changes else p
            for p in items
            if p.cp not in changes or changes[p.cp]
        ]
        for role, items in pool.items()
    }
    reject = {p.cp for role, items in groups.items() for p in items if not valid(role, p, rules)}
    return {role: [p for p in items if p.cp not in reject] for role, items in groups.items()}
