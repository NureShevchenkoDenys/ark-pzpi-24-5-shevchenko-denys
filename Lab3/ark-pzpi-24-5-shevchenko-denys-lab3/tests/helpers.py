"""Спільна основа автоматизованих тестів серверної частини."""

from __future__ import annotations

import math
import tempfile
import unittest

from coolbench.app import create_app
from manage import DEMO_DEVICE_KEY, DEMO_PASSWORD, seed_demo_data

API = "/api/v1"


class ServerTestCase(unittest.TestCase):
    """Створює окрему тимчасову базу даних для кожного тесту."""

    def setUp(self):
        self._directory = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.app = create_app(self._directory.name)
        with self.app.extensions["session_factory"]() as session:
            seed_demo_data(session)
        self.client = self.app.test_client()
        self.tokens = {}

    def tearDown(self):
        self.app.extensions["engine"].dispose()
        self._directory.cleanup()

    def request(self, method, path, role="admin", body=None, headers=None):
        all_headers = dict(headers or {})
        if role:
            all_headers["Authorization"] = f"Bearer {self.token(role)}"
        return self.client.open(
            API + path, method=method, json=body, headers=all_headers
        )

    def token(self, role):
        if role not in self.tokens:
            response = self.client.post(
                f"{API}/auth/login",
                json={"email": f"{role}@coolbench.test", "password": DEMO_PASSWORD},
            )
            self.tokens[role] = response.json["token"]
        return self.tokens[role]

    def device(self, method, path, body=None):
        return self.request(
            method, path, role=None, body=body, headers={"X-Device-Key": DEMO_DEVICE_KEY}
        )

    def complete_run(self, profile_id, current, final_temperature, tau=60.0):
        """Проводить випробування з ідеальною кривою охолодження."""
        run = self.request(
            "POST", "/runs", "operator", {"stand_id": 1, "profile_id": profile_id}
        ).json
        measurements = [
            sample(
                index,
                temperature=final_temperature
                + (50 - final_temperature) * math.exp(-index * 5 / tau),
                current=current,
            )
            for index in range(121)
        ]
        self.device(
            "POST",
            f"/device/runs/{run['id']}/measurements",
            {"measurements": measurements},
        )
        self.device("POST", f"/device/runs/{run['id']}/finish", {"aborted": False})
        return run["id"]


def sample(sequence, **changes):
    """Повертає допустиме вимірювання з окремими змінами."""
    return {
        "sequence": sequence,
        "elapsed_seconds": sequence * 5.0,
        "temperature": 40.0,
        "humidity": 40.0,
        "current": 0.2,
        "fan_rpm": 1500,
        "duty": 60.0,
        **changes,
    }
