"""Перелік модулів API, увімкнених у цій версії серверної частини."""

from .api import admin, alerts, analytics, auth, device, privacy, profiles, runs, stands

BLUEPRINTS = (
    auth.blueprint,
    stands.blueprint,
    profiles.blueprint,
    runs.blueprint,
    device.blueprint,
    alerts.blueprint,
    analytics.blueprint,
    admin.blueprint,
    privacy.blueprint,
)
