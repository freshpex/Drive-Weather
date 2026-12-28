import unittest
from decimal import Decimal

from apps.analysis.domain.risk import (
    RiskLevel,
    assess_weather_risk,
    pounds_to_kilograms,
)


def assess(wind=None, rain=None, snow=None, load_lb=0):
    return assess_weather_risk(
        wind_mph=wind,
        rain_in_per_hour=rain,
        snow_in_per_hour=snow,
        load_kg=pounds_to_kilograms(load_lb),
    )


class RiskThresholdTests(unittest.TestCase):
    def test_wind_threshold_edges(self):
        cases = [
            ("24.99", RiskLevel.LOW),
            ("25", RiskLevel.MODERATE),
            ("34.99", RiskLevel.MODERATE),
            ("35", RiskLevel.HIGH),
            ("44.99", RiskLevel.HIGH),
            ("45", RiskLevel.SEVERE),
            ("54.99", RiskLevel.SEVERE),
            ("55", RiskLevel.NO_TRAVEL),
        ]
        for value, expected in cases:
            with self.subTest(wind=value):
                self.assertEqual(assess(wind=value).level, expected)

    def test_rain_threshold_edges(self):
        cases = [
            ("0.099", RiskLevel.LOW),
            ("0.10", RiskLevel.MODERATE),
            ("0.249", RiskLevel.MODERATE),
            ("0.25", RiskLevel.HIGH),
            ("0.499", RiskLevel.HIGH),
            ("0.50", RiskLevel.SEVERE),
            ("1.00", RiskLevel.SEVERE),
            ("1.001", RiskLevel.NO_TRAVEL),
        ]
        for value, expected in cases:
            with self.subTest(rain=value):
                self.assertEqual(assess(rain=value).level, expected)

    def test_snow_threshold_edges(self):
        cases = [
            ("0.499", RiskLevel.LOW),
            ("0.5", RiskLevel.MODERATE),
            ("0.999", RiskLevel.MODERATE),
            ("1.0", RiskLevel.HIGH),
            ("1.999", RiskLevel.HIGH),
            ("2.0", RiskLevel.SEVERE),
            ("3.0", RiskLevel.SEVERE),
            ("3.001", RiskLevel.NO_TRAVEL),
        ]
        for value, expected in cases:
            with self.subTest(snow=value):
                self.assertEqual(assess(snow=value).level, expected)

    def test_wind_load_overrides_are_strictly_greater_than_limits(self):
        cases = [
            (45, 30000, RiskLevel.SEVERE),
            (45, "30000.01", RiskLevel.NO_TRAVEL),
            (35, 40000, RiskLevel.HIGH),
            (35, "40000.01", RiskLevel.SEVERE),
        ]
        for wind, load, expected in cases:
            with self.subTest(wind=wind, load=load):
                result = assess_weather_risk(
                    wind_mph=wind,
                    rain_in_per_hour=None,
                    snow_in_per_hour=None,
                    load_kg=pounds_to_kilograms(load),
                )
                self.assertEqual(result.level, expected)

    def test_simultaneous_conditions_use_most_serious_level(self):
        self.assertEqual(assess(wind=26, rain="0.25", snow="0.5").level, RiskLevel.HIGH)
        self.assertEqual(
            assess(wind=55, rain="0.1", snow="0.5").level, RiskLevel.NO_TRAVEL
        )

    def test_missing_weather_is_unknown_not_low(self):
        result = assess()
        self.assertIsNone(result.level)
        self.assertEqual(result.missing, ("wind", "rain", "snow"))
        partial = assess(wind=20)
        self.assertEqual(partial.level, RiskLevel.LOW)
        self.assertEqual(partial.missing, ("rain", "snow"))

    def test_zero_and_light_loads_keep_base_wind_classification(self):
        self.assertEqual(assess(wind=45, load_lb=0).level, RiskLevel.SEVERE)
        self.assertEqual(assess(wind=35, load_lb=100).level, RiskLevel.HIGH)

    def test_invalid_measurements_and_load_are_rejected(self):
        for value in (-1, "NaN", "Infinity", "bad"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                assess(wind=value)
        with self.assertRaises(ValueError):
            assess(load_lb=-1)

    def test_pound_conversion_uses_exact_decimal_factor(self):
        self.assertEqual(pounds_to_kilograms(100), Decimal("45.35923700"))


if __name__ == "__main__":
    unittest.main()
