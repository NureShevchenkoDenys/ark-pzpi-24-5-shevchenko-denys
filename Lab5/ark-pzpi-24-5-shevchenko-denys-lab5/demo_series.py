"""Проводить серію випробувань усіх погоджених профілів через Web API.

Сценарій працює разом зі справжнім стендом або його програмним симулятором:
планує випробування, очікує завершення та виводить рекомендацію сервера.
"""

from __future__ import annotations

import argparse
import json
import ssl
import time
import urllib.error
import urllib.request

POLL_INTERVAL_SECONDS = 0.5
UNFINISHED = ("planned", "running")


class ApiClient:
    """Мінімальний клієнт Web API, що перевіряє сертифікат сервера."""

    def __init__(self, base_url: str, certificate: str | None) -> None:
        self._base_url = f"{base_url.rstrip('/')}/api/v1"
        self._context = None
        if certificate:
            self._context = ssl.create_default_context(cafile=certificate)
        self._token = None

    def login(self, email: str, password: str) -> None:
        body = {"email": email, "password": password}
        self._token = self.request("POST", "/auth/login", body)["token"]

    def request(self, method: str, path: str, body: dict | None = None) -> dict:
        headers = {"Content-Type": "application/json", "Accept-Language": "uk"}
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        data = None if body is None else json.dumps(body).encode("utf-8")
        request = urllib.request.Request(
            self._base_url + path, data=data, headers=headers, method=method
        )
        try:
            with urllib.request.urlopen(request, context=self._context) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            message = json.load(error)["error"]["message"]
            raise SystemExit(f"Помилка {error.code}: {message}") from error


def run_test(client: ApiClient, stand_id: int, profile: dict, duration: int) -> int:
    """Планує одне випробування та очікує його завершення пристроєм."""
    run = client.request(
        "POST",
        "/runs",
        {
            "stand_id": stand_id,
            "profile_id": profile["id"],
            "duration_seconds": duration,
        },
    )
    while run["status"] in UNFINISHED:
        time.sleep(POLL_INTERVAL_SECONDS)
        run = client.request("GET", f"/runs/{run['id']}")
    print(f"Випробування № {run['id']}: {profile['name']} — {run['status']}")
    return run["id"]


def print_comparison(result: dict) -> None:
    """Виводить таблицю порівняння та пояснення."""
    unit = result["temperature_unit"]
    print(f"\n{'Профіль':<24}{'Оцінка':>8}{'P, Вт':>9}{'Похибка, ' + unit:>14}"
          f"{'Усталення, с':>14}{'Економія, %':>13}")
    for item in result["ranking"]:
        print(
            f"{item['profile_name']:<24}{item['score']:>8.3f}"
            f"{item['average_power']:>9.3f}{item['tracking_error']:>14.2f}"
            f"{item['settling_seconds']:>14.1f}{item['saving_percent']:>13.1f}"
        )
    print()
    for sentence in result["explanation"]:
        print(sentence)


def main() -> None:
    parser = argparse.ArgumentParser(description="Серія випробувань CoolBench")
    parser.add_argument("--server", default="https://127.0.0.1:8443")
    parser.add_argument("--certificate", help="файл сертифіката сервера")
    parser.add_argument("--email", default="engineer@coolbench.test")
    parser.add_argument("--password", required=True)
    parser.add_argument("--stand", type=int, default=1)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--duration", type=int, default=600)
    arguments = parser.parse_args()

    client = ApiClient(arguments.server, arguments.certificate)
    client.login(arguments.email, arguments.password)
    profiles = client.request("GET", "/profiles?status=approved")["items"]
    for _ in range(arguments.repeats):
        for profile in profiles:
            run_test(client, arguments.stand, profile, arguments.duration)
    print_comparison(
        client.request(
            "GET", f"/analytics/stands/{arguments.stand}/recommendation"
        )
    )


if __name__ == "__main__":
    main()
