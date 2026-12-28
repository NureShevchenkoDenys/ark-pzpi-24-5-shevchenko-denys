"""Тести математичних методів і аналітичних запитів."""

from __future__ import annotations

import math
import unittest

from coolbench.models import Measurement
from coolbench.services.psychrometrics import dew_point
from coolbench.services.recommendation import (
    ProfileSummary,
    Weights,
    confidence_interval,
    rank_profiles,
)
from coolbench.services.thermal_analysis import analyze_run, integrate_energy
from tests.helpers import ServerTestCase


def make_series(temperature, current=0.5, count=121, step=5.0):
    return [
        Measurement(
            sequence=index,
            elapsed_seconds=index * step,
            temperature=temperature(index * step),
            humidity=40.0,
            current=current,
            fan_rpm=1500,
            duty=60.0,
        )
        for index in range(count)
    ]


class FormulaTests(unittest.TestCase):
    def test_dew_point_matches_reference_value(self):
        # Довідкове значення для 25 °C і 60 % становить 16,7 °C.
        self.assertAlmostEqual(dew_point(25, 60), 16.7, places=1)

    def test_energy_of_constant_load(self):
        series = make_series(lambda _: 30.0, current=0.5, count=721)
        # 12 В * 0,5 А * 1 год = 6 Вт·год.
        self.assertAlmostEqual(integrate_energy(series, 12.0), 6.0)

    def test_time_constant_is_recovered(self):
        series = make_series(lambda time: 35 + 15 * math.exp(-time / 60))
        metrics = analyze_run(series, 12.0, target=35.0, settling_band=1.0)
        self.assertAlmostEqual(metrics.time_constant_seconds, 60, delta=1)
        self.assertGreater(metrics.determination, 0.999)
        # Теоретично 60 * ln(15) = 162,5 с; крок вимірювань становить 5 с.
        self.assertAlmostEqual(metrics.settling_seconds, 165)

    def test_unsettled_run_has_no_settling_time(self):
        metrics = analyze_run(make_series(lambda _: 50.0), 12.0, 35.0, 1.0)
        self.assertIsNone(metrics.settling_seconds)
        self.assertIsNone(metrics.time_constant_seconds)
        self.assertAlmostEqual(metrics.tracking_error, 15)

    def test_confidence_interval(self):
        # s = 1, n = 3, t = 4,303: 4,303 / sqrt(3) = 2,484.
        self.assertAlmostEqual(confidence_interval([1, 2, 3]), 2.484, places=3)
        self.assertIsNone(confidence_interval([1]))

    def test_ranking_and_pareto_front(self):
        summaries = [
            ProfileSummary(1, "економний", 1, 1.0, None, 2.0, 100, 50),
            ProfileSummary(2, "точний", 1, 2.0, None, 1.0, 100, 50),
            ProfileSummary(3, "невдалий", 1, 3.0, None, 3.0, 200, 60),
        ]
        ranking = rank_profiles(summaries, Weights(0.7, 0.1, 0.1, 0.1))
        self.assertEqual([item.summary.profile_id for item in ranking], [1, 2, 3])
        self.assertEqual(
            [item.is_pareto_optimal for item in ranking], [True, True, False]
        )
        self.assertAlmostEqual(ranking[-1].score, 0)


class AnalyticsApiTests(ServerTestCase):
    def test_recommendation_prefers_efficient_profile(self):
        self.complete_run(1, current=0.9, final_temperature=30)
        self.complete_run(3, current=0.3, final_temperature=35)
        path = "/analytics/stands/1/recommendation"
        result = self.request("GET", path, "operator").json
        best = result["ranking"][0]
        self.assertEqual(best["profile_name"], "ПІД-регулятор")
        self.assertAlmostEqual(best["saving_percent"], 66.7)
        self.assertIn("ПІД-регулятор", result["explanation"][0])

    def test_metrics_use_imperial_units(self):
        run_id = self.complete_run(3, current=0.3, final_temperature=35)
        self.request("PATCH", "/auth/me", "operator", {"unit_system": "imperial"})
        metrics = self.request("GET", f"/runs/{run_id}/metrics", "operator").json
        self.assertEqual(metrics["temperature_unit"], "°F")
        self.assertAlmostEqual(metrics["peak_temperature"], 122.0)

    def test_csv_export_supports_code_pages(self):
        run_id = self.complete_run(3, current=0.3, final_temperature=35)
        path = f"/runs/{run_id}/measurements.csv"
        self.assertTrue(self.request("GET", path).data.startswith(b"\xef\xbb\xbf"))
        legacy = self.request("GET", f"{path}?encoding=windows-1251").data
        self.assertTrue(legacy.startswith(b"sequence;"))


if __name__ == "__main__":
    unittest.main()
