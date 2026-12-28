import unittest
from datetime import datetime, timezone
from decimal import Decimal

from apps.analysis.domain.weather import (
    WeatherPayloadError,
    cm_per_hour_to_inches_per_hour,
    kmh_to_mph,
    mm_per_hour_to_inches_per_hour,
    normalize_open_meteo_hourly,
)


class WeatherNormalizationTests(unittest.TestCase):
    def test_unit_conversions_use_exact_factors(self):
        self.assertEqual(kmh_to_mph(Decimal("80.4672")), Decimal(50))
        self.assertEqual(mm_per_hour_to_inches_per_hour("25.4"), Decimal(1))
        self.assertEqual(cm_per_hour_to_inches_per_hour("2.54"), Decimal(1))

    def test_missing_values_remain_missing(self):
        self.assertIsNone(kmh_to_mph(None))
        self.assertIsNone(mm_per_hour_to_inches_per_hour(None))
        self.assertIsNone(cm_per_hour_to_inches_per_hour(None))

    def test_open_meteo_hourly_values_are_normalized_and_combined(self):
        samples = normalize_open_meteo_hourly(
            {
                "hourly": {
                    "time": ["2026-12-28T08:00", "2026-12-28T09:00Z"],
                    "wind_speed_10m": [80.4672, None],
                    "rain": [12.7, None],
                    "showers": [12.7, 0],
                    "snowfall": [2.54, None],
                }
            }
        )
        self.assertEqual(
            samples[0].forecast_at, datetime(2026, 12, 28, 8, tzinfo=timezone.utc)
        )
        self.assertEqual(samples[0].wind_mph, Decimal(50))
        self.assertEqual(samples[0].rain_in_per_hour, Decimal(1))
        self.assertEqual(samples[0].snow_in_per_hour, Decimal(1))
        self.assertIsNone(samples[1].wind_mph)
        self.assertEqual(samples[1].rain_in_per_hour, Decimal(0))
        self.assertIsNone(samples[1].snow_in_per_hour)

    def test_missing_rain_and_showers_are_not_reported_as_zero(self):
        sample = normalize_open_meteo_hourly(
            {"hourly": {"time": ["2026-12-28T08:00Z"]}}
        )[0]
        self.assertIsNone(sample.rain_in_per_hour)

    def test_mismatched_provider_arrays_are_rejected(self):
        with self.assertRaises(WeatherPayloadError):
            normalize_open_meteo_hourly(
                {"hourly": {"time": ["2026-12-28T08:00Z"], "rain": []}}
            )

    def test_invalid_provider_weather_is_rejected(self):
        with self.assertRaises(WeatherPayloadError):
            normalize_open_meteo_hourly(
                {
                    "hourly": {
                        "time": ["2026-12-28T08:00Z"],
                        "wind_speed_10m": [-1],
                    }
                }
            )


if __name__ == "__main__":
    unittest.main()
