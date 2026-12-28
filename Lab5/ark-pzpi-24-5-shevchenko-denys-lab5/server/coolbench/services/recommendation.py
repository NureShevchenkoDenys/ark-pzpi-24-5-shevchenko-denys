"""Порівняння профілів і вибір найкращого режиму охолодження."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from .thermal_analysis import RunMetrics

# Критичні значення розподілу Стьюдента для довірчої ймовірності 95 %.
STUDENT_95 = (
    12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228,
    2.201, 2.179, 2.160, 2.145, 2.131, 2.120, 2.110, 2.101, 2.093, 2.086,
    2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048, 2.045, 2.042,
)  # fmt: skip
NORMAL_95 = 1.960


@dataclass(frozen=True)
class Weights:
    """Вагові коефіцієнти критеріїв, нормовані до одиничної суми."""

    power: float
    error: float
    settling: float
    peak: float

    @classmethod
    def from_settings(cls, settings: dict[str, float]) -> Weights:
        raw = [
            settings[f"weight_{name}"] for name in ("power", "error", "settling", "peak")
        ]
        total = sum(raw)
        if total == 0:
            # Нульові ваги означають, що всі критерії однаково важливі.
            return cls(0.25, 0.25, 0.25, 0.25)
        return cls(*(value / total for value in raw))


@dataclass(frozen=True)
class ProfileSummary:
    """Усереднені показники всіх випробувань одного профілю."""

    profile_id: int
    profile_name: str
    run_count: int
    power: float
    power_interval: float | None
    error: float
    settling: float
    peak: float


@dataclass(frozen=True)
class RankedProfile:
    """Профіль з інтегральною оцінкою від 0 (найгірша) до 1 (найкраща)."""

    summary: ProfileSummary
    score: float
    is_pareto_optimal: bool
    saving_percent: float


def confidence_interval(values: Sequence[float]) -> float | None:
    """Повертає половину ширини 95-відсоткового довірчого інтервалу."""
    count = len(values)
    if count < 2:
        return None
    mean = sum(values) / count
    variance = sum((value - mean) ** 2 for value in values) / (count - 1)
    degrees = count - 1
    quantile = STUDENT_95[degrees - 1] if degrees <= len(STUDENT_95) else NORMAL_95
    return quantile * math.sqrt(variance / count)


def summarize_profile(
    profile_id: int, profile_name: str, metrics: Sequence[RunMetrics]
) -> ProfileSummary:
    """Усереднює показники повторних випробувань."""
    count = len(metrics)
    powers = [item.average_power for item in metrics]
    # Якщо режим не усталився, штрафом є повна тривалість випробування.
    settlings = [
        item.duration_seconds if item.settling_seconds is None else item.settling_seconds
        for item in metrics
    ]
    return ProfileSummary(
        profile_id=profile_id,
        profile_name=profile_name,
        run_count=count,
        power=sum(powers) / count,
        power_interval=confidence_interval(powers),
        error=sum(item.tracking_error for item in metrics) / count,
        settling=sum(settlings) / count,
        peak=sum(item.peak_temperature for item in metrics) / count,
    )


def rank_profiles(
    summaries: Sequence[ProfileSummary], weights: Weights
) -> list[RankedProfile]:
    """Упорядковує профілі за зваженою сумою нормованих критеріїв."""
    if not summaries:
        return []
    penalties = [0.0] * len(summaries)
    for criterion in ("power", "error", "settling", "peak"):
        normalized = _normalize([getattr(item, criterion) for item in summaries])
        weight = getattr(weights, criterion)
        penalties = [
            total + weight * value for total, value in zip(penalties, normalized)
        ]

    highest_power = max(item.power for item in summaries)
    ranked = [
        RankedProfile(
            summary=summary,
            score=1 - penalty,
            is_pareto_optimal=_is_pareto_optimal(summary, summaries),
            saving_percent=_saving_percent(summary.power, highest_power),
        )
        for summary, penalty in zip(summaries, penalties)
    ]
    return sorted(ranked, key=lambda item: item.score, reverse=True)


def _normalize(values: Sequence[float]) -> list[float]:
    """Мінімаксне нормування: 0 відповідає найкращому значенню, 1 — найгіршому."""
    lowest, highest = min(values), max(values)
    if math.isclose(lowest, highest):
        return [0.0] * len(values)
    return [(value - lowest) / (highest - lowest) for value in values]


def _is_pareto_optimal(
    candidate: ProfileSummary, summaries: Sequence[ProfileSummary]
) -> bool:
    """Перевіряє, що жоден профіль не кращий водночас за енергією та точністю."""
    return not any(
        other.power <= candidate.power
        and other.error <= candidate.error
        and (other.power < candidate.power or other.error < candidate.error)
        for other in summaries
    )


def _saving_percent(power: float, highest_power: float) -> float:
    return 0.0 if highest_power == 0 else (1 - power / highest_power) * 100
