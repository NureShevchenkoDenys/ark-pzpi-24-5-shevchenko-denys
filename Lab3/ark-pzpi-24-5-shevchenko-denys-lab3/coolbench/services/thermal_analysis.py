"""Математична обробка часового ряду одного випробування."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from ..errors import ConflictError
from ..models import Measurement
from .psychrometrics import condensation_margin

SECONDS_PER_HOUR = 3600
MIN_SAMPLES = 10
MIN_TEMPERATURE_DROP = 2.0
MIN_REGRESSION_POINTS = 5
# Частка повного спаду температури, на якій експонента ще добре помітна.
REGRESSION_DROP_SHARE = 0.9
# Кінцева температура Tк є середнім значенням останньої десятої частини запису.
TAIL_DIVISOR = 10


@dataclass(frozen=True)
class RunMetrics:
    """Показники якості одного випробування в метричних одиницях."""

    sample_count: int
    duration_seconds: float
    energy_wh: float
    average_power: float
    mean_temperature: float
    temperature_deviation: float
    tracking_error: float
    peak_temperature: float
    settling_seconds: float | None
    time_constant_seconds: float | None
    determination: float | None
    min_condensation_margin: float
    average_duty: float


@dataclass(frozen=True)
class CoolingFit:
    """Результат апроксимації охолодження законом Ньютона."""

    time_constant: float
    determination: float


def analyze_run(
    samples: Sequence[Measurement],
    voltage: float,
    target: float,
    settling_band: float,
) -> RunMetrics:
    """Обчислює всі показники випробування за його вимірюваннями."""
    if len(samples) < MIN_SAMPLES:
        raise ConflictError("not_enough_data")
    duration = samples[-1].elapsed_seconds - samples[0].elapsed_seconds
    if duration <= 0:
        raise ConflictError("not_enough_data")

    settling = find_settling_time(samples, target, settling_band)
    steady = select_steady_samples(samples, settling)
    temperatures = [item.temperature for item in steady]
    mean = sum(temperatures) / len(temperatures)
    energy = integrate_energy(samples, voltage)
    fit = fit_cooling_curve(samples)

    return RunMetrics(
        sample_count=len(samples),
        duration_seconds=duration,
        energy_wh=energy,
        average_power=energy * SECONDS_PER_HOUR / duration,
        mean_temperature=mean,
        temperature_deviation=root_mean_square(temperatures, mean),
        tracking_error=root_mean_square(temperatures, target),
        peak_temperature=max(item.temperature for item in samples),
        settling_seconds=settling,
        time_constant_seconds=fit.time_constant if fit else None,
        determination=fit.determination if fit else None,
        min_condensation_margin=min(
            condensation_margin(item.temperature, item.humidity) for item in samples
        ),
        average_duty=sum(item.duty for item in samples) / len(samples),
    )


def integrate_energy(samples: Sequence[Measurement], voltage: float) -> float:
    """Інтегрує потужність методом трапецій і повертає енергію у Вт·год."""
    ampere_seconds = 0.0
    for previous, current in zip(samples, samples[1:]):
        interval = current.elapsed_seconds - previous.elapsed_seconds
        ampere_seconds += (previous.current + current.current) / 2 * interval
    return voltage * ampere_seconds / SECONDS_PER_HOUR


def root_mean_square(values: Sequence[float], reference: float) -> float:
    """Обчислює середньоквадратичне відхилення значень від опорного."""
    return math.sqrt(sum((value - reference) ** 2 for value in values) / len(values))


def find_settling_time(
    samples: Sequence[Measurement], target: float, band: float
) -> float | None:
    """Знаходить момент, після якого температура не виходить за межі смуги."""
    settled_from = None
    for item in reversed(samples):
        if abs(item.temperature - target) > band:
            break
        settled_from = item.elapsed_seconds
    if settled_from is None:
        return None
    return settled_from - samples[0].elapsed_seconds


def select_steady_samples(
    samples: Sequence[Measurement], settling: float | None
) -> Sequence[Measurement]:
    """Виділяє усталену ділянку; без неї береться друга половина запису."""
    if settling is None:
        return samples[len(samples) // 2 :]
    start = samples[0].elapsed_seconds + settling
    return [item for item in samples if item.elapsed_seconds >= start]


def fit_cooling_curve(samples: Sequence[Measurement]) -> CoolingFit | None:
    """Оцінює сталу часу охолодження методом найменших квадратів.

    За законом Ньютона T(t) = Tк + (T0 - Tк) * exp(-t / tau), тому залежність
    ln((T - Tк) / (T0 - Tк)) від часу є прямою з нахилом -1 / tau.
    """
    tail = samples[-max(1, len(samples) // TAIL_DIVISOR) :]
    final_temperature = sum(item.temperature for item in tail) / len(tail)
    total_drop = samples[0].temperature - final_temperature
    if total_drop < MIN_TEMPERATURE_DROP:
        return None
    threshold = total_drop * (1 - REGRESSION_DROP_SHARE)
    points = []
    for item in samples:
        excess = item.temperature - final_temperature
        if excess <= threshold:
            break
        points.append(
            (
                item.elapsed_seconds - samples[0].elapsed_seconds,
                math.log(excess / total_drop),
            )
        )
    if len(points) < MIN_REGRESSION_POINTS:
        return None
    return _regress_exponent(points)


def _regress_exponent(points: Sequence[tuple[float, float]]) -> CoolingFit | None:
    """Будує лінійну регресію та обчислює коефіцієнт детермінації."""
    count = len(points)
    mean_x = sum(x for x, _ in points) / count
    mean_y = sum(y for _, y in points) / count
    covariance = sum((x - mean_x) * (y - mean_y) for x, y in points)
    variance_x = sum((x - mean_x) ** 2 for x, _ in points)
    variance_y = sum((y - mean_y) ** 2 for _, y in points)
    if variance_x == 0 or variance_y == 0:
        return None
    slope = covariance / variance_x
    if slope >= 0:
        return None
    return CoolingFit(
        time_constant=-1 / slope,
        determination=covariance**2 / (variance_x * variance_y),
    )
