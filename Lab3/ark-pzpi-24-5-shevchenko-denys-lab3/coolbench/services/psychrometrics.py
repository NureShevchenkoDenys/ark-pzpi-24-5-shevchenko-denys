"""Психрометричні обчислення для вологого повітря."""

from __future__ import annotations

import math

# Коефіцієнти формули Магнуса для діапазону від -45 до +60 °C.
MAGNUS_A = 17.62
MAGNUS_B = 243.12
MIN_HUMIDITY = 1.0


def dew_point(temperature: float, humidity: float) -> float:
    """Обчислює температуру точки роси (°C) за формулою Магнуса."""
    relative = max(humidity, MIN_HUMIDITY) / 100
    gamma = math.log(relative) + MAGNUS_A * temperature / (MAGNUS_B + temperature)
    return MAGNUS_B * gamma / (MAGNUS_A - gamma)


def condensation_margin(temperature: float, humidity: float) -> float:
    """Повертає запас між температурою повітря та точкою роси."""
    return temperature - dew_point(temperature, humidity)
