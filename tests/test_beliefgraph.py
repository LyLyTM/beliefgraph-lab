import unittest
from fractions import Fraction as F

from beliefgraph.core import (
    balanced_parents, binary_tree, cascade_stale, census_writer_patterns,
    chain_parents, complete_graph, conditional_rates, cycle_graph,
    detector_table, distances, funnel, hop_coverage, majority_accuracy,
    order_census, pair_distance_census, path_graph, repair_propagation,
    replica_stale, stale_exposures, star_graph, star_parents, two_person,
)


class TestFunnel(unittest.TestCase):
    def test_nested_counts_conditional_rates(self):
        r = conditional_rates(30, 27, 26, 30)
        self.assertEqual(r["detect"], F(1))
        self.assertEqual(r["repair_given_detect"], F(9, 10))
        self.assertEqual(r["serve_given_repair"], F(26, 27))
        self.assertEqual(r["serve_clean"], F(13, 15))

    def test_funnel_multiplies_stages(self):
        r = funnel(F(9, 10), F(9, 10), F(9, 10), F(9, 10))
        self.assertEqual(r["repair"], F(81, 100))
        self.assertEqual(r["serve_clean"], F(729, 1000))
        self.assertEqual(r["answer"], F(9729, 10000))
        self.assertEqual(r["gap"], F(2439, 10000))

    def test_perfect_answerer_hides_everything(self):
        r = funnel(F(1, 2), F(1, 2), F(1, 2), F(1))
        self.assertEqual(r["answer"], F(1))
        self.assertEqual(r["serve_clean"], F(1, 8))
        self.assertEqual(r["gap"], F(7, 8))

    def test_no_pick_newest_answer_equals_serve_clean(self):
        r = funnel(F(4, 5), F(4, 5), F(4, 5), F(0))
        self.assertEqual(r["answer"], r["serve_clean"])


class TestGraph(unittest.TestCase):
    def test_path_distances(self):
        self.assertEqual(distances(path_graph(4))[0], {0: 0, 1: 1, 2: 2, 3: 3})
        self.assertEqual(pair_distance_census(path_graph(12))[11], 1)

    def test_star_two_hops_cover_all(self):
        self.assertEqual(hop_coverage(star_graph(12), 1)["coverage"], F(1, 6))
        self.assertEqual(hop_coverage(star_graph(12), 2)["coverage"], F(1))
        self.assertEqual(hop_coverage(star_graph(12), 2)["pairs_examined"], 66)

    def test_path_three_hops(self):
        c = hop_coverage(path_graph(12), 3)
        self.assertEqual(c["coverage"], F(5, 11))
        self.assertEqual(c["pairs_examined"], 30)

    def test_cycle_and_complete(self):
        self.assertEqual(hop_coverage(cycle_graph(12), 3)["coverage"], F(6, 11))
        self.assertEqual(hop_coverage(complete_graph(12), 1)["coverage"], F(1))
        self.assertEqual(hop_coverage(binary_tree(15), 3)["coverage"], F(53, 105))

    def test_unreachable_pairs_never_covered(self):
        adj = {0: [1], 1: [0], 2: []}
        self.assertEqual(pair_distance_census(adj)[None], 2)
        self.assertEqual(hop_coverage(adj, 99)["coverage"], F(1, 3))


class TestOrder(unittest.TestCase):
    def test_owner_invariant_newest_depends_on_order(self):
        census = order_census([("owner", 1), ("b", 0), ("c", 0)], "owner")
        self.assertEqual(census["owner"], {1: F(1)})
        self.assertEqual(census["newest"], {0: F(2, 3), 1: F(1, 3)})
        self.assertEqual(census["majority"], {0: F(1)})

    def test_majority_tie_follows_newest(self):
        census = order_census(
            [("owner", 1), ("b", 1), ("c", 0), ("d", 0)], "owner")
        self.assertEqual(census["majority"], {0: F(1, 2), 1: F(1, 2)})
        self.assertEqual(census["owner"], {1: F(1)})


class TestTwoPerson(unittest.TestCase):
    def test_wait_never_retires_without_decision(self):
        r = two_person(F(3, 5), F(7, 10), F(19, 20), F(4, 5))
        self.assertEqual(r["wait_for_human"]["retired_without_decision"], F(0))
        self.assertEqual(r["wait_for_human"]["unresolved"], F(1, 5))
        self.assertEqual(r["wait_for_human"]["correct"], F(19, 25))

    def test_wait_then_owner_beats_owner_when_human_better(self):
        r = two_person(F(3, 5), F(7, 10), F(19, 20), F(4, 5))
        self.assertEqual(r["wait_then_owner"]["correct"], F(22, 25))
        self.assertGreater(r["wait_then_owner"]["correct"],
                           r["owner_wins"]["correct"])
        self.assertEqual(
            r["wait_then_owner"]["retired_without_decision"], F(1, 5))

    def test_owner_equal_human_wait_adds_nothing(self):
        r = two_person(F(19, 20), F(7, 10), F(19, 20), F(4, 5))
        self.assertEqual(r["wait_then_owner"]["correct"], F(19, 20))


class TestDetector(unittest.TestCase):
    def setUp(self):
        self.conflict = {0: 2, 1: 5, 2: 10, 3: 13}
        self.ordinary = {0: 60, 1: 25, 2: 5, 3: 0}

    def test_threshold_rows(self):
        rows = detector_table(self.conflict, self.ordinary, F(1, 10))
        self.assertEqual(rows[1]["sensitivity"], F(14, 15))
        self.assertEqual(rows[1]["ordinary_recall"], F(2, 3))
        self.assertEqual(rows[2]["precision"], F(23, 38))
        self.assertEqual(rows[3]["precision"], F(1))

    def test_precision_collapses_with_prevalence(self):
        rare = detector_table(self.conflict, self.ordinary, F(1, 100))
        self.assertEqual(rare[2]["precision"], F(23, 188))
        self.assertEqual(rare[1]["precision"], F(14, 509))

    def test_flag_everything_kills_ordinary_recall(self):
        rows = detector_table(self.conflict, self.ordinary, F(1, 10))
        self.assertEqual(rows[0]["sensitivity"], F(1))
        self.assertEqual(rows[0]["ordinary_recall"], F(0))


class TestQueryTime(unittest.TestCase):
    def test_single_reader_exactly_one_stale_serve(self):
        for q in (F(1, 100), F(1, 20), F(1, 2), F(9, 10)):
            r = stale_exposures(q, 1, 52)
            self.assertEqual(r["expected_stale_serves_forever"], F(1))

    def test_more_readers_more_stale_serves(self):
        one = stale_exposures(F(1, 20), 1, 52)["expected_stale_serves_forever"]
        many = stale_exposures(F(1, 20), 20, 52)["expected_stale_serves_forever"]
        self.assertGreater(many, one)
        self.assertAlmostEqual(float(many), 1.5588, places=3)

    def test_rarely_queried_conflict_survives(self):
        r = stale_exposures(F(1, 100), 1, 52)
        self.assertAlmostEqual(float(r["prob_never_queried"]), 0.5930, places=3)
        self.assertEqual(r["prob_never_queried"] + r["prob_repaired_by_end"], F(1))


class TestCascade(unittest.TestCase):
    def test_direct_only_leaves_deep_nodes_stale(self):
        self.assertEqual(
            cascade_stale(chain_parents(12), F(1))["direct_only_stale_frac"],
            F(5, 6))
        self.assertEqual(
            cascade_stale(star_parents(12), F(1))["direct_only_stale_frac"],
            F(0))
        self.assertEqual(
            cascade_stale(balanced_parents(15), F(1))["direct_only_stale_frac"],
            F(4, 5))

    def test_perfect_edges_no_stale(self):
        for parents in (chain_parents(30), star_parents(12),
                        balanced_parents(15)):
            self.assertEqual(cascade_stale(parents, F(1))["stale_frac"], F(0))

    def test_chain_staler_than_star_same_edge(self):
        chain = cascade_stale(chain_parents(12), F(9, 10))["stale_frac"]
        star = cascade_stale(star_parents(12), F(9, 10))["stale_frac"]
        self.assertEqual(star, F(11, 120))
        self.assertGreater(chain, star)

    def test_stale_by_depth_formula(self):
        r = cascade_stale(chain_parents(6), F(1, 2))
        self.assertEqual(r["stale_by_depth"][5], F(31, 32))
        self.assertEqual(r["stale_by_depth"][0], F(0))


class TestReplicasVoting(unittest.TestCase):
    def test_quorum_useless_at_half_repaired(self):
        for quorum in (1, 3, 5):
            self.assertEqual(replica_stale(5, F(1, 2), quorum), F(1, 2))

    def test_quorum_helps_when_mostly_repaired(self):
        self.assertEqual(replica_stale(5, F(9, 10), 1), F(1, 10))
        self.assertEqual(replica_stale(5, F(9, 10), 3), F(7, 250))
        self.assertLess(replica_stale(5, F(9, 10), 5),
                        replica_stale(5, F(9, 10), 3))

    def test_propagation_expectation_grows_with_replicas(self):
        e1 = repair_propagation(1, F(1, 2))["expected_periods"]
        e10 = repair_propagation(10, F(1, 2))["expected_periods"]
        self.assertAlmostEqual(float(e1), 2.0, places=9)
        self.assertAlmostEqual(float(e10), 4.7256, places=3)

    def test_common_shock_caps_majority(self):
        self.assertEqual(majority_accuracy(15, F(3, 5), F(1)), F(3, 5))
        self.assertGreater(majority_accuracy(15, F(3, 5), F(0)),
                           majority_accuracy(15, F(3, 5), F(1, 2)))
        self.assertEqual(majority_accuracy(1, F(3, 5), F(1, 2)), F(3, 5))

    def test_writer_pattern_census(self):
        census = census_writer_patterns(4)
        self.assertEqual(census["tied"], F(3, 8))
        self.assertEqual(
            census["majority_right"] + census["majority_wrong"]
            + census["tied"], F(1))


if __name__ == "__main__":
    unittest.main()
