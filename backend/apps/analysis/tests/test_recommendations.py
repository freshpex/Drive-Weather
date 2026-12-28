import unittest

from apps.analysis.domain.recommendations import (
    METERS_PER_MILE,
    CheckpointRisk,
    evaluate_route,
    recommend_route,
)
from apps.analysis.domain.risk import RiskLevel


def route(route_id, levels, travel_minutes, miles=100):
    total_m = miles * METERS_PER_MILE
    distances = [index * total_m / (len(levels) - 1) for index in range(len(levels))]
    checkpoints = tuple(
        CheckpointRisk(distance_m=distance, level=level)
        for distance, level in zip(distances, levels, strict=True)
    )
    return evaluate_route(route_id, total_m, travel_minutes * 60, checkpoints)


class RecommendationTests(unittest.TestCase):
    def test_severe_miles_take_priority_over_all_lower_metrics(self):
        severe = route("severe", [RiskLevel.SEVERE, RiskLevel.LOW, RiskLevel.LOW], 300)
        quicker = route("quicker", [RiskLevel.LOW, RiskLevel.HIGH, RiskLevel.HIGH], 100)
        self.assertEqual(recommend_route([severe, quicker]).route_id, "quicker")

    def test_high_miles_are_compared_only_after_severe_miles(self):
        high_risk = route(
            "high-risk", [RiskLevel.HIGH, RiskLevel.LOW, RiskLevel.LOW], 300
        )
        no_high = route(
            "no-high", [RiskLevel.MODERATE, RiskLevel.MODERATE, RiskLevel.LOW], 100
        )
        self.assertEqual(recommend_route([high_risk, no_high]).route_id, "no-high")

    def test_average_risk_precedes_travel_time(self):
        lower_average = route(
            "lower-average",
            [RiskLevel.MODERATE, RiskLevel.LOW, RiskLevel.LOW, RiskLevel.LOW],
            300,
        )
        faster = route(
            "faster",
            [RiskLevel.LOW, RiskLevel.MODERATE, RiskLevel.MODERATE, RiskLevel.SEVERE],
            100,
        )
        self.assertEqual(
            recommend_route([faster, lower_average]).route_id, "lower-average"
        )

    def test_travel_time_breaks_risk_ties(self):
        later = route("later", [RiskLevel.LOW, RiskLevel.LOW], 200)
        earlier = route("earlier", [RiskLevel.LOW, RiskLevel.LOW], 100)
        self.assertEqual(recommend_route([later, earlier]).route_id, "earlier")

    def test_no_travel_is_a_hard_exclusion_even_at_destination(self):
        blocked = route("blocked", [RiskLevel.LOW, RiskLevel.NO_TRAVEL], 1)
        safe = route("safe", [RiskLevel.MODERATE, RiskLevel.LOW], 500)
        result = recommend_route([blocked, safe])
        self.assertEqual(result.route_id, "safe")
        self.assertTrue(blocked.blocked)

    def test_all_blocked_and_empty_routes_have_clear_results(self):
        blocked = route("blocked", [RiskLevel.NO_TRAVEL, RiskLevel.LOW], 100)
        self.assertIsNone(recommend_route([blocked]).route_id)
        self.assertIn("No safe option", recommend_route([blocked]).explanation)
        self.assertIsNone(recommend_route([]).route_id)

    def test_missing_forecast_is_reported_and_not_counted_as_low(self):
        result = route("partial", [None, RiskLevel.LOW], 100, miles=50)
        self.assertAlmostEqual(result.unknown_miles, 50)
        self.assertAlmostEqual(result.low_miles, 0)
        self.assertIsNone(result.average_risk)
        self.assertIn("Forecast unavailable", recommend_route([result]).explanation)

    def test_missing_destination_is_not_preferred_over_measured_risk(self):
        partial = route("partial", [RiskLevel.LOW, None], 10)
        measured = route("measured", [RiskLevel.SEVERE, RiskLevel.LOW], 900)
        self.assertIsNone(recommend_route([partial]).route_id)
        self.assertEqual(recommend_route([partial, measured]).route_id, "measured")

    def test_segment_miles_account_for_the_entire_route(self):
        result = route(
            "mixed",
            [RiskLevel.LOW, RiskLevel.MODERATE, RiskLevel.HIGH, RiskLevel.SEVERE],
            120,
            miles=60,
        )
        self.assertAlmostEqual(
            result.low_miles
            + result.moderate_miles
            + result.high_miles
            + result.severe_miles,
            60,
        )
        self.assertEqual(result.affected_checkpoints, 3)

    def test_invalid_checkpoint_ranges_are_rejected(self):
        with self.assertRaises(ValueError):
            evaluate_route(
                "bad",
                100_000,
                100,
                (
                    CheckpointRisk(1, RiskLevel.LOW),
                    CheckpointRisk(100_000, RiskLevel.LOW),
                ),
            )


if __name__ == "__main__":
    unittest.main()
