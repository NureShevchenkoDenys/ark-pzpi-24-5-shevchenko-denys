"""Перелік модулів API, увімкнених у цій версії серверної частини."""

from .api import alerts, auth, device, profiles, runs, stands

BLUEPRINTS = (
    auth.blueprint,
    stands.blueprint,
    profiles.blueprint,
    runs.blueprint,
    device.blueprint,
    alerts.blueprint,
)
