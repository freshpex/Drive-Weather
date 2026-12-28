import unittest
from datetime import datetime, timezone

from apps.analysis.domain.checkpoints import (
    RouteCoordinate,
    TimingAnchor,
    generate_checkpoints,
)


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        self.departure = datetime(2026, 12, 28, 8, tzinfo=timezone.utc)
        self.route = (
            RouteCoordinate(0, 0),
            RouteCoordinate(0, 0.25),
            RouteCoordinate(0.25, 0.25),
        )
        self.total = 2 * 27_798.7

    def test_samples_geometry_by_cumulative_distance_and_includes_endpoints(self):
        checkpoints = generate_checkpoints(
            self.route, 20_000, self.departure, 7_200
        )
        self.assertEqual([item.sequence for item in checkpoints], [0, 1, 2, 3])
        self.assertAlmostEqual(checkpoints[-1].distance_m, self.total, delta=30)
        self.assertEqual(checkpoints[0].coordinate, self.route[0])
        self.assertEqual(checkpoints[-1].coordinate, self.route[-1])
        self.assertAlmostEqual(checkpoints[1].coordinate.longitude, 0.180, delta=0.002)

    def test_eta_interpolates_by_route_progress_when_timing_is_unavailable(self):
        checkpoints = generate_checkpoints(
            self.route, 20_000, self.departure, 7_200
        )
        self.assertAlmostEqual(
            (checkpoints[1].estimated_arrival - self.departure).total_seconds(),
            20_000 / self.total * 7_200,
            delta=1,
        )

    def test_provider_timing_anchors_override_linear_eta_interpolation(self):
        checkpoints = generate_checkpoints(
            self.route,
            20_000,
            self.departure,
            7_200,
            timing_anchors=(TimingAnchor(20_000, 2_500),),
        )
        self.assertEqual(
            (checkpoints[1].estimated_arrival - self.departure).total_seconds(),
            2_500,
        )

    def test_duplicate_vertices_are_removed(self):
        checkpoints = generate_checkpoints(
            (self.route[0], self.route[0], self.route[-1]),
            20_000,
            self.departure,
            7_200,
        )
        self.assertEqual(checkpoints[0].coordinate, self.route[0])
        self.assertEqual(checkpoints[-1].coordinate, self.route[-1])

    def test_invalid_geometry_interval_duration_and_time_are_rejected(self):
        cases = [
            ((self.route[0],), 10, self.departure, 100),
            (self.route, 0, self.departure, 100),
            (self.route, 10, self.departure, -1),
            (self.route, 10, datetime(2026, 12, 28), 100),
        ]
        for route, interval, departure, duration in cases:
            with self.subTest(interval=interval, duration=duration):
                with self.assertRaises(ValueError):
                    generate_checkpoints(route, interval, departure, duration)

    def test_invalid_timing_anchors_are_rejected(self):
        for anchor in (TimingAnchor(20_000, 8_000), TimingAnchor(20_000, float("nan"))):
            with self.subTest(anchor=anchor):
                with self.assertRaises(ValueError):
                    generate_checkpoints(
                        self.route,
                        20_000,
                        self.departure,
                        7_200,
                        timing_anchors=(anchor,),
                    )


if __name__ == "__main__":
    unittest.main()
