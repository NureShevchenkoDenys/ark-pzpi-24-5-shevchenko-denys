"""Тести взаємодії API з базою даних."""

from __future__ import annotations

import unittest

from tests.helpers import ServerTestCase, sample


class AuthenticationTests(ServerTestCase):
    def test_registration_requires_consent(self):
        body = {
            "email": "new@example.test",
            "password": "long-password",
            "full_name": "Новий Користувач",
        }
        self.assertEqual(self.request("POST", "/auth/register", None, body).status_code, 422)
        body["consent"] = True
        response = self.request("POST", "/auth/register", None, body)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json["role"], "operator")
        self.assertNotIn("password_hash", response.json)

    def test_missing_token_is_rejected_in_requested_language(self):
        response = self.request(
            "GET", "/stands", None, headers={"Accept-Language": "en"}
        )
        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.json["error"]["message"], "Authentication is required."
        )

    def test_password_change_revokes_old_token(self):
        body = {"password": "another-password"}
        self.assertEqual(
            self.request("PATCH", "/auth/me", "operator", body).status_code, 200
        )
        self.assertEqual(self.request("GET", "/auth/me", "operator").status_code, 401)


class StandAndProfileTests(ServerTestCase):
    def test_stand_crud(self):
        body = {"name": "Стенд № 2", "serial_number": "CB-0002"}
        created = self.request("POST", "/stands", "engineer", body)
        self.assertEqual(created.status_code, 201)
        self.assertIn("device_key", created.json)
        path = f"/stands/{created.json['id']}"
        changed = self.request("PATCH", path, "engineer", {"location": "Полиця 1"})
        self.assertEqual(changed.json["location"], "Полиця 1")
        self.assertNotIn("device_key", self.request("GET", path).json)
        self.assertEqual(self.request("DELETE", path, "engineer").status_code, 204)
        self.assertEqual(self.request("GET", path).status_code, 404)

    def test_operator_cannot_create_stand(self):
        body = {"name": "Стенд № 2", "serial_number": "CB-0002"}
        self.assertEqual(
            self.request("POST", "/stands", "operator", body).status_code, 403
        )

    def test_duplicate_serial_number_is_conflict(self):
        body = {"name": "Копія", "serial_number": "CB-ESP32-0001"}
        self.assertEqual(
            self.request("POST", "/stands", "engineer", body).status_code, 409
        )

    def test_names_follow_ukrainian_alphabet(self):
        for number, name in enumerate(("Ящик", "Їжак", "Ґава", "Гак")):
            body = {"name": name, "serial_number": f"SORT-{number}"}
            self.request("POST", "/stands", "engineer", body)
        names = [item["name"] for item in self.request("GET", "/stands").json["items"]]
        self.assertEqual(names, ["Гак", "Ґава", "Їжак", "Стенд № 1", "Ящик"])

    def test_profile_is_locked_after_approval(self):
        body = {"name": "Чернетка", "mode": "pid", "kp": 5}
        profile = self.request("POST", "/profiles", "engineer", body).json
        path = f"/profiles/{profile['id']}"
        planned = {"stand_id": 1, "profile_id": profile["id"]}
        self.assertEqual(
            self.request("POST", "/runs", "operator", planned).status_code, 409
        )
        self.request("POST", f"{path}/approve", "engineer")
        self.assertEqual(
            self.request("PATCH", path, "engineer", {"kp": 7}).status_code, 409
        )

    def test_invalid_duty_range_is_rejected(self):
        body = {"name": "Хибний", "mode": "pid", "min_duty": 80, "max_duty": 20}
        self.assertEqual(
            self.request("POST", "/profiles", "engineer", body).status_code, 422
        )


class RunTests(ServerTestCase):
    def setUp(self):
        super().setUp()
        self.run_id = self.request(
            "POST", "/runs", "operator", {"stand_id": 1, "profile_id": 3}
        ).json["id"]
        self.path = f"/device/runs/{self.run_id}/measurements"

    def send(self, *measurements):
        return self.device("POST", self.path, {"measurements": list(measurements)})

    def test_stand_accepts_only_one_unfinished_run(self):
        body = {"stand_id": 1, "profile_id": 1}
        self.assertEqual(
            self.request("POST", "/runs", "operator", body).status_code, 409
        )

    def test_repeated_batch_is_not_duplicated(self):
        self.assertEqual(self.send(sample(0), sample(1)).json["accepted"], 2)
        self.assertEqual(self.send(sample(1), sample(2)).json["accepted"], 1)
        stored = self.request("GET", f"/runs/{self.run_id}/measurements").json
        self.assertEqual(stored["total"], 3)
        assignment = self.device("GET", "/device/assignment").json
        self.assertEqual(assignment["run"]["next_sequence"], 3)

    def test_impossible_measurement_is_rejected(self):
        self.assertEqual(self.send(sample(0, humidity=140)).status_code, 422)
        self.assertEqual(self.request("GET", f"/runs/{self.run_id}").json["status"], "planned")

    def test_unknown_device_is_rejected(self):
        response = self.request(
            "GET", "/device/assignment", None, headers={"X-Device-Key": "wrong"}
        )
        self.assertEqual(response.status_code, 401)

    def test_hazards_create_alerts_once(self):
        self.send(sample(0, temperature=75), sample(1, temperature=76))
        self.send(*(sample(index, fan_rpm=0) for index in range(2, 6)))
        self.send(sample(6, temperature=20, humidity=99))
        alerts = self.request("GET", "/alerts?open=true").json
        kinds = sorted(item["kind"] for item in alerts["items"])
        self.assertEqual(kinds, ["condensation", "fan_stall", "overheat"])
        path = f"/alerts/{alerts['items'][0]['id']}/acknowledge"
        self.assertIsNotNone(self.request("POST", path).json["acknowledged_at"])

    def test_fan_stall_is_detected_across_batches(self):
        for index in range(3):
            self.assertEqual(self.request("GET", "/alerts").json["total"], 0)
            self.send(sample(index, fan_rpm=0))
        alerts = self.request("GET", "/alerts").json["items"]
        self.assertEqual([item["kind"] for item in alerts], ["fan_stall"])

    def test_finished_run_rejects_measurements(self):
        self.send(sample(0))
        finish = f"/device/runs/{self.run_id}/finish"
        self.assertEqual(self.device("POST", finish, {}).json["status"], "completed")
        self.assertEqual(self.send(sample(1)).status_code, 409)

    def test_run_without_measurements_is_aborted(self):
        finish = f"/device/runs/{self.run_id}/finish"
        self.assertEqual(self.device("POST", finish, {}).json["status"], "aborted")


if __name__ == "__main__":
    unittest.main()
