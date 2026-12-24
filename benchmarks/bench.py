"""Eight exact tables for beliefgraph-lab. Run: python3 -m benchmarks.bench"""

from fractions import Fraction as F

from beliefgraph.core import (
    balanced_parents, binary_tree, cascade_stale, chain_parents,
    complete_graph, conditional_rates, cycle_graph, detector_table, funnel,
    hop_coverage, majority_accuracy, order_census, path_graph,
    repair_propagation, replica_stale, stale_exposures, star_graph,
    star_parents, two_person,
)


def pct(x):
    return f"{float(x) * 100:6.2f}%"


def table1_funnel():
    print("== 1. Detect -> repair -> serve-clean -> answer funnel ==")
    print("  nested counts 30/27/26 of 30 imply conditional rates:",
          {k: str(v) for k, v in conditional_rates(30, 27, 26, 30).items()})
    for stage in (F(1), F(9, 10), F(4, 5), F(3, 5)):
        r = funnel(stage, stage, stage, F(9, 10))
        print(f"  each stage={stage}  detect={pct(r['detect'])}"
              f" repair={pct(r['repair'])} serve-clean={pct(r['serve_clean'])}"
              f" answer={pct(r['answer'])} gap={pct(r['gap'])}")


def table2_hops():
    print("== 2. Write-time check reach: topic graph, 12 topics ==")
    graphs = [("path", path_graph(12)), ("cycle", cycle_graph(12)),
              ("star", star_graph(12)), ("binary-tree", binary_tree(15)),
              ("complete", complete_graph(12))]
    for name, g in graphs:
        cells = []
        for h in (1, 2, 3):
            c = hop_coverage(g, h)
            cells.append(f"h={h}: {pct(c['coverage'])} ({c['pairs_examined']} pairs)")
        print(f"  {name:12s} " + "  ".join(cells))


def table3_order():
    print("== 3. Order census: all write orders, final value census ==")
    cases = [
        ([("owner", 1), ("b", 0), ("c", 0)], "owner"),
        ([("owner", 1), ("b", 1), ("c", 0), ("d", 0)], "owner"),
        ([("owner", 1), ("b", 0), ("c", 0), ("d", 0), ("e", 0)], "owner"),
    ]
    for statements, owner in cases:
        census = order_census(statements, owner)
        print(f"  {statements}")
        for policy, dist in census.items():
            print(f"    {policy:9s} " +
                  "  ".join(f"value {v}: {pct(p)}" for v, p in dist.items()))


def table4_two_person():
    print("== 4. Two-person conflict: owner vs newest vs human ==")
    print("  newest_acc=7/10 human_acc=19/20 human_responds=4/5")
    for owner_acc in (F(1, 2), F(3, 5), F(7, 10), F(4, 5), F(19, 20)):
        r = two_person(owner_acc, F(7, 10), F(19, 20), F(4, 5))
        print(f"  owner_acc={owner_acc}  " + "  ".join(
            f"{name}={pct(v['correct'])}"
            f"(unresolved {pct(v['unresolved'])},"
            f" retired-no-decision {pct(v['retired_without_decision'])})"
            for name, v in r.items()))


def table5_detector():
    print("== 5. Detector threshold: sensitivity vs ordinary recall ==")
    conflict = {0: 2, 1: 5, 2: 10, 3: 13}
    ordinary = {0: 60, 1: 25, 2: 5, 3: 0}
    for prevalence in (F(1, 10), F(1, 100)):
        print(f"  conflict prevalence={prevalence}")
        for row in detector_table(conflict, ordinary, prevalence):
            print(f"    threshold={row['threshold']} sens={pct(row['sensitivity'])}"
                  f" ordinary-recall={pct(row['ordinary_recall'])}"
                  f" precision={pct(row['precision'])}")


def table6_query_time():
    print("== 6. Query-time repair: expected stale serves ==")
    for q in (F(1, 100), F(1, 20), F(1, 5), F(1, 2)):
        cells = []
        for readers in (1, 5, 20):
            r = stale_exposures(q, readers, 52)
            cells.append(f"readers={readers}:"
                         f" {float(r['expected_stale_serves_forever']):.3f}")
        print(f"  query_prob/reader/period={q}  " + "  ".join(cells))
    r = stale_exposures(F(1, 100), 1, 52)
    print(f"  q=1/100, 1 reader, 52 periods: never queried"
          f" {pct(r['prob_never_queried'])}")


def table7_cascade():
    print("== 7. Cascade: root fact changes, derived facts in a tree ==")
    trees = [("chain-12", chain_parents(12)), ("star-12", star_parents(12)),
             ("balanced-15", balanced_parents(15)),
             ("chain-30", chain_parents(30))]
    for name, parents in trees:
        cells = []
        for edge in (F(1), F(9, 10), F(1, 2)):
            r = cascade_stale(parents, edge)
            cells.append(f"edge={edge}: stale {pct(r['stale_frac'])}")
        direct = cascade_stale(parents, F(1))["direct_only_stale_frac"]
        print(f"  {name:12s} " + "  ".join(cells)
              + f"  direct-only stale {pct(direct)}")


def table8_replicas_voting():
    print("== 8. Replicas and writer voting ==")
    for share in (F(1, 2), F(4, 5), F(9, 10), F(99, 100)):
        cells = "  ".join(
            f"quorum={q}: {pct(replica_stale(5, share, q))}"
            for q in (1, 3, 5))
        print(f"  repaired share={share}  stale serve  {cells}")
    for n in (1, 3, 10, 50):
        r = repair_propagation(n, F(1, 2))
        print(f"  replicas={n:2d} per-period repair=1/2"
              f"  E[periods until all repaired]="
              f"{float(r['expected_periods']):.3f}")
    for shock in (F(0), F(1, 4), F(1, 2), F(1)):
        cells = "  ".join(
            f"k={k}: {pct(majority_accuracy(k, F(3, 5), shock))}"
            for k in (1, 3, 5, 9, 15))
        print(f"  writer acc=3/5 common-shock={shock}  majority  {cells}")


if __name__ == "__main__":
    for table in (table1_funnel, table2_hops, table3_order,
                  table4_two_person, table5_detector, table6_query_time,
                  table7_cascade, table8_replicas_voting):
        table()
        print()
