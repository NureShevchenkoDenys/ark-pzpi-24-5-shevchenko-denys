"""Тести функцій адміністрування та захисту персональних даних."""

from __future__ import annotations

import unittest

from manage import DEMO_PASSWORD
from tests.helpers import ServerTestCase


class AdministrationTests(ServerTestCase):
    def test_only_administrator_has_access(self):
        for path in ("/admin/users", "/admin/audit", "/admin/backups"):
            self.assertEqual(self.request("GET", path, "engineer").status_code, 403)

    def test_blocked_user_loses_access(self):
        self.token("operator")
        self.request("PATCH", "/admin/users/3", body={"is_active": False})
        self.assertEqual(self.request("GET", "/stands", "operator").status_code, 401)

    def test_last_administrator_is_protected(self):
        body = {"role": "operator"}
        self.assertEqual(
            self.request("PATCH", "/admin/users/1", body=body).status_code, 409
        )
        self.assertEqual(self.request("DELETE", "/admin/users/1").status_code, 409)

    def test_settings_are_validated(self):
        changed = self.request("PATCH", "/admin/settings", body={"weight_power": 0.8})
        self.assertEqual(changed.json["weight_power"], 0.8)
        for body in ({"weight_power": 5}, {"unknown": 1}):
            self.assertEqual(
                self.request("PATCH", "/admin/settings", body=body).status_code, 422
            )

    def test_backup_and_restore(self):
        name = self.request("POST", "/admin/backups").json["name"]
        self.request("PATCH", "/stands/1", body={"name": "Змінена назва"})
        restored = self.request("POST", f"/admin/backups/{name}/restore")
        self.assertEqual(restored.status_code, 200)
        self.assertEqual(self.request("GET", "/stands/1").json["name"], "Стенд № 1")
        self.assertEqual(len(self.request("GET", "/admin/backups").json["items"]), 2)

    def test_damaged_backup_is_rejected(self):
        directory = self.app.config["COOLBENCH"].backup_dir
        directory.mkdir()
        name = "coolbench-20260101-000000-000000.db"
        (directory / name).write_bytes(b"not a database" * 100)
        for candidate in (name, "missing.db", "coolbench.db"):
            response = self.request("POST", f"/admin/backups/{candidate}/restore")
            self.assertIn(response.status_code, (400, 404))

    def test_export_and_import(self):
        document = self.request("GET", "/admin/export").json
        document["profiles"].append({"name": "Імпортований", "mode": "fixed"})
        result = self.request("POST", "/admin/import", body=document).json
        self.assertEqual(result["profiles_created"], 1)
        drafts = self.request("GET", "/profiles?status=draft").json["items"]
        self.assertEqual([item["name"] for item in drafts], ["Імпортований"])

    def test_certificate_is_issued(self):
        self.assertFalse(self.request("GET", "/admin/certificate").json["installed"])
        issued = self.request("POST", "/admin/certificate", body={"host": "localhost"})
        self.assertEqual(issued.status_code, 201)
        self.assertGreaterEqual(issued.json["days_left"], 364)

    def test_actions_are_audited(self):
        self.request("POST", "/admin/backups")
        records = self.request("GET", "/admin/audit?action=backup").json
        self.assertEqual(records["total"], 1)
        self.assertEqual(records["items"][0]["user_id"], 1)


class PrivacyTests(ServerTestCase):
    def test_personal_data_export(self):
        data = self.request("GET", "/privacy/export", "operator").json
        self.assertEqual(data["account"]["email"], "operator@coolbench.test")
        self.assertNotIn("password_hash", data["account"])

    def test_erasure_keeps_anonymous_results(self):
        run_id = self.complete_run(3, current=0.3, final_temperature=35)
        body = {"password": "wrong"}
        self.assertEqual(
            self.request("DELETE", "/privacy/account", "operator", body).status_code, 401
        )
        body = {"password": DEMO_PASSWORD}
        self.assertEqual(
            self.request("DELETE", "/privacy/account", "operator", body).status_code, 204
        )
        self.assertIsNone(self.request("GET", f"/runs/{run_id}").json["started_by_id"])


if __name__ == "__main__":
    unittest.main()
