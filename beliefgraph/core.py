"""Exact toy model of conflict detection/repair/serving in shared agent memory.

Every probability and expectation is a Fraction.  The model is defined by
this lab; it does not reproduce any author's system or benchmark.  The
pipeline is deliberately split into stages -- detect a conflict at write
time, durably repair (retire the losing fact), serve the corrected value
without the outdated one, and answer a question -- because a correct
answer can hide an unrepaired memory.
"""

from collections import deque
from fractions import Fraction as F
from itertools import permutations, product
from math import comb


# ---------------------------------------------------------------- funnel

def funnel(detect, repair_given_detect, serve_given_repair, pick_newest):
    """Stage probabilities for one planted conflict.

    detect: P(conflict noticed at write time)
    repair_given_detect: P(losing fact durably retired | detected)
    serve_given_repair: P(served value is the corrected one alone | repaired)
    pick_newest: P(answerer picks the corrected value when both are served)

    Returns dict with detect / repair / serve_clean / answer / gap, where
    gap = answer - serve_clean is the share of correct answers that hide
    an unrepaired (or not cleanly served) memory.
    """
    repair = detect * repair_given_detect
    serve_clean = repair * serve_given_repair
    answer = serve_clean + (1 - serve_clean) * pick_newest
    return {
        "detect": detect,
        "repair": repair,
        "serve_clean": serve_clean,
        "answer": answer,
        "gap": answer - serve_clean,
        "answer_given_not_clean": pick_newest,
    }


def conditional_rates(detected, repaired, served_clean, total):
    """Implied conditional stage rates from nested counts (detected >=
    repaired >= served_clean)."""
    return {
        "detect": F(detected, total),
        "repair_given_detect": F(repaired, detected) if detected else F(0),
        "serve_given_repair": F(served_clean, repaired) if repaired else F(0),
        "serve_clean": F(served_clean, total),
    }


# ------------------------------------------------------------- topic graph

def distances(adj):
    """All-pairs shortest paths (BFS) for an undirected adjacency dict."""
    out = {}
    for src in adj:
        dist = {src: 0}
        queue = deque([src])
        while queue:
            u = queue.popleft()
            for v in adj[u]:
                if v not in dist:
                    dist[v] = dist[u] + 1
                    queue.append(v)
        out[src] = dist
    return out


def pair_distance_census(adj):
    """Counts of unordered topic pairs by graph distance (None = unreachable)."""
    dist = distances(adj)
    census = {}
    nodes = sorted(adj)
    for i, u in enumerate(nodes):
        for v in nodes[i + 1:]:
            d = dist[u].get(v)
            census[d] = census.get(d, 0) + 1
    return census


def hop_coverage(adj, hops):
    """Share of topic pairs whose conflict a write-time check that looks
    `hops` links away can even see, plus candidate pairs examined."""
    census = pair_distance_census(adj)
    total = sum(census.values())
    seen = sum(c for d, c in census.items() if d is not None and d <= hops)
    return {"coverage": F(seen, total), "pairs_examined": seen, "pairs": total}


def path_graph(n):
    return {i: ([i - 1] if i else []) + ([i + 1] if i < n - 1 else [])
            for i in range(n)}


def cycle_graph(n):
    return {i: [(i - 1) % n, (i + 1) % n] for i in range(n)}


def star_graph(n):
    adj = {0: list(range(1, n))}
    for i in range(1, n):
        adj[i] = [0]
    return adj


def complete_graph(n):
    return {i: [j for j in range(n) if j != i] for i in range(n)}


def binary_tree(n):
    adj = {i: [] for i in range(n)}
    for i in range(n):
        for c in (2 * i + 1, 2 * i + 2):
            if c < n:
                adj[i].append(c)
                adj[c].append(i)
    return adj


# ------------------------------------------------------------ order census

def order_census(statements, owner):
    """All write orders of `statements` = list of (author, value).

    Policies: newest-wins (last write), owner-wins (the owner's statement,
    whenever written), majority (most common value, ties -> newest among
    tied).  Returns, per policy, the census of final values over all
    permutations and how often the final value depends on order at all.
    """
    policies = {"newest": {}, "owner": {}, "majority": {}}
    orders = list(permutations(statements))
    for order in orders:
        newest = order[-1][1]
        owner_val = next(v for a, v in order if a == owner)
        counts = {}
        for _, v in order:
            counts[v] = counts.get(v, 0) + 1
        top = max(counts.values())
        majority = next(v for _, v in reversed(order) if counts[v] == top)
        for name, val in (("newest", newest), ("owner", owner_val),
                          ("majority", majority)):
            policies[name][val] = policies[name].get(val, 0) + 1
    total = len(orders)
    return {
        name: {v: F(c, total) for v, c in sorted(census.items())}
        for name, census in policies.items()
    }


# ------------------------------------------------------- two-person policy

def two_person(owner_acc, newest_acc, human_acc, human_responds):
    """One contested fact, two writers.

    owner_acc: P(topic owner's value is the correct one)
    newest_acc: P(the later statement is correct)
    human_acc / human_responds: a person asked to decide answers correctly
    with prob human_acc and actually responds with prob human_responds;
    until then both values stay active (unresolved, nothing retired).
    """
    return {
        "owner_wins": {"correct": owner_acc, "unresolved": F(0),
                       "retired_without_decision": F(1)},
        "newest_wins": {"correct": newest_acc, "unresolved": F(0),
                        "retired_without_decision": F(1)},
        "wait_for_human": {
            "correct": human_responds * human_acc,
            "unresolved": 1 - human_responds,
            "retired_without_decision": F(0),
        },
        "wait_then_owner": {
            "correct": human_responds * human_acc
                       + (1 - human_responds) * owner_acc,
            "unresolved": F(0),
            "retired_without_decision": 1 - human_responds,
        },
    }


# ------------------------------------------------------- detector tradeoff

def detector_table(conflict_scores, ordinary_scores, prevalence):
    """Threshold census for a write-time conflict detector.

    conflict_scores / ordinary_scores: dict score -> count (exact census
    of planted conflicts and of ordinary, non-conflicting writes).
    A write scoring >= threshold is flagged.  Flagging an ordinary write
    retires a good fact, so ordinary recall = 1 - false-positive rate.
    Precision uses the conflict prevalence among all writes (Bayes).
    """
    rows = []
    scores = sorted(set(conflict_scores) | set(ordinary_scores))
    thresholds = scores + [scores[-1] + 1]
    n_conf = sum(conflict_scores.values())
    n_ord = sum(ordinary_scores.values())
    for t in thresholds:
        tp = sum(c for s, c in conflict_scores.items() if s >= t)
        fp = sum(c for s, c in ordinary_scores.items() if s >= t)
        sens = F(tp, n_conf)
        fpr = F(fp, n_ord)
        flagged = prevalence * sens + (1 - prevalence) * fpr
        precision = prevalence * sens / flagged if flagged else F(0)
        rows.append({
            "threshold": t, "sensitivity": sens, "fpr": fpr,
            "ordinary_recall": 1 - fpr, "precision": precision,
        })
    return rows


# ------------------------------------------------- query-time vs write-time

def stale_exposures(query_prob, readers, periods):
    """Expected stale serves of one unrepaired conflict.

    Write-time repair removes it before any serve (0 exposures if repair
    succeeds).  Query-time repair only fixes it at the first query that
    touches it: each period, each of `readers` readers independently
    queries this fact with prob query_prob; every query before the
    repairing one is a stale exposure, and the repairing query itself is
    answered from the unrepaired memory.  Exact via the geometric law of
    the first-query period, truncated at `periods`.
    """
    p_any = 1 - (1 - query_prob) ** readers  # P(>=1 query in a period)
    survive = (1 - p_any) ** periods  # P(no query in `periods` periods)
    # Geometric sum: E[stale serves] = readers*q * (1 - survive) / p_any.
    # In the repairing period every query still sees the stale memory.
    expected = readers * query_prob * (1 - survive) / p_any if p_any else F(0)
    return {
        "expected_stale_serves": expected,
        "expected_stale_serves_forever": (
            readers * query_prob / p_any if p_any else None),
        "prob_never_queried": survive,
        "prob_repaired_by_end": 1 - survive,
    }


def answer_hides_unrepaired(query_prob, pick_newest):
    """Query-time resolution: the answer is correct whenever the answerer
    picks the newer of the two active values, yet the memory stays
    unrepaired until a query happens to touch the conflict."""
    return {
        "answer_correct": pick_newest,
        "memory_repaired_before_query": F(0),
        "gap": pick_newest,
        "expected_periods_to_repair": 1 / query_prob if query_prob else None,
    }


# ----------------------------------------------------------------- cascade

def cascade_stale(parents, edge_repair):
    """A root fact changes; derived facts hang in a tree (`parents[i]` =
    parent of i, root's parent is None).  Repair propagates along each
    edge independently with prob edge_repair; a node is stale if any edge
    on its path from the root failed to propagate.  Direct-only repair
    fixes depth-1 nodes and leaves everything deeper stale.
    """
    depth = {}
    for i in range(len(parents)):
        d, j = 0, i
        while parents[j] is not None:
            j = parents[j]
            d += 1
        depth[i] = d
    n = len(parents)
    stale = sum(1 - edge_repair ** depth[i] for i in range(n)) / n
    direct = F(sum(1 for i in range(n) if depth[i] >= 2), n)
    by_depth = {}
    for i in range(n):
        by_depth.setdefault(depth[i], []).append(1 - edge_repair ** depth[i])
    return {
        "stale_frac": stale,
        "direct_only_stale_frac": direct,
        "stale_by_depth": {d: sum(v) / len(v) for d, v in sorted(by_depth.items())},
        "depths": depth,
    }


def chain_parents(n):
    return [None] + [i - 1 for i in range(1, n)]


def star_parents(n):
    return [None] + [0] * (n - 1)


def balanced_parents(n):
    return [None] + [(i - 1) // 2 for i in range(1, n)]


# ---------------------------------------------------------------- replicas

def replica_stale(n_replicas, repaired_share, read_quorum=1):
    """Repair has reached a `repaired_share` of replicas (each replica
    independently repaired with that prob).  A read samples `read_quorum`
    replicas; with quorum 1 the serve is stale iff that replica is
    unrepaired; with a majority quorum it is stale iff a majority of the
    sampled replicas are unrepaired (ties count as stale: both values
    served).  Exact binomial census.
    """
    q = 1 - repaired_share  # P(one replica still stale)
    stale = F(0)
    for k in range(read_quorum + 1):
        if 2 * k >= read_quorum:  # stale at least half of the quorum
            stale += F(comb(read_quorum, k)) * q ** k * (1 - q) ** (read_quorum - k)
    return stale


def repair_propagation(n_replicas, per_period):
    """Periods until every replica is repaired, each unrepaired replica
    independently repaired with prob per_period each period.  Returns
    P(all repaired by period t) for t = 0.. and the exact expectation
    E[max of n geometrics] via the tail sum, truncated where the tail
    drops below 1e-12 (returned as an exact Fraction of the partial sum
    plus the truncation bound)."""
    def cdf(t):
        return (1 - (1 - per_period) ** t) ** n_replicas
    expected = F(0)
    t = 0
    while True:
        tail = 1 - cdf(t)
        expected += tail
        t += 1
        if tail < F(1, 10 ** 12) and t > 1:
            break
    return {"cdf": cdf, "expected_periods": expected, "truncated_at": t}


# ------------------------------------------------------------ writer voting

def majority_accuracy(n_writers, acc, common_shock):
    """k writers vote on a fact.  With prob common_shock they all copy one
    shared (possibly wrong) source of accuracy acc; otherwise they judge
    independently with accuracy acc.  Majority wins, ties broken by coin.
    Exact binomial mixture.  n_writers must be odd for a clean majority;
    even n uses the tie rule above."""
    indep = F(0)
    for k in range(n_writers + 1):
        p = F(comb(n_writers, k)) * acc ** k * (1 - acc) ** (n_writers - k)
        if 2 * k > n_writers:
            indep += p
        elif 2 * k == n_writers:
            indep += p / 2
    return common_shock * acc + (1 - common_shock) * indep


def census_writer_patterns(n_writers):
    """All 2^k correctness patterns of k writers: share where majority is
    right, wrong, or tied (uniform census, no accuracy weighting)."""
    right = wrong = tied = 0
    for pattern in product((0, 1), repeat=n_writers):
        k = sum(pattern)
        if 2 * k > n_writers:
            right += 1
        elif 2 * k < n_writers:
            wrong += 1
        else:
            tied += 1
    total = 2 ** n_writers
    return {"majority_right": F(right, total), "majority_wrong": F(wrong, total),
            "tied": F(tied, total)}
