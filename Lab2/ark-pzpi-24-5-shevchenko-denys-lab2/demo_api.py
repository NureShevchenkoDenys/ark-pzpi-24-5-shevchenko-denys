"""Показує основні запити програмного інтерфейсу CoolBench.

Сервер із демонстраційними даними має бути запущений командою
`python manage.py run --port 8080`.
"""

from __future__ import annotations

import argparse
import json
import urllib.error
import urllib.request

from manage import DEMO_DEVICE_KEY, DEMO_PASSWORD


class DemoClient:
    """Надсилає запит і друкує його разом із відповіддю."""

    def __init__(self, server: str, has_pauses: bool) -> None:
        self._base_url = server.rstrip("/") + "/api/v1"
        self._has_pauses = has_pauses

    def show(
        self,
        title: str,
        method: str,
        path: str,
        body: dict | None = None,
        headers: dict | None = None,
        is_secret: bool = False,
    ) -> dict:
        print(f"\n=== {title}\n{method} /api/v1{path}")
        if body is not None and not is_secret:
            print("Запит:    ", json.dumps(body, ensure_ascii=False))
        status, answer = self._send(method, path, body, headers or {})
        shown = "маркер отримано" if is_secret else json.dumps(answer, ensure_ascii=False)
        print(f"Відповідь: {status} {shown}")
        if self._has_pauses:
            input("Натисніть Enter, щоб продовжити...")
        return answer

    def _send(
        self, method: str, path: str, body: dict | None, headers: dict
    ) -> tuple[int, dict]:
        request = urllib.request.Request(
            self._base_url + path,
            data=None if body is None else json.dumps(body).encode(),
            headers={
                "Content-Type": "application/json",
                "Accept-Language": "uk",
                **headers,
            },
            method=method,
        )
        try:
            with urllib.request.urlopen(request) as response:
                return response.status, json.load(response)
        except urllib.error.HTTPError as error:
            return error.code, json.load(error)


def run_demo(client: DemoClient) -> None:
    client.show("Запит без входу відхиляється", "GET", "/stands")

    credentials = {"email": "engineer@coolbench.test", "password": DEMO_PASSWORD}
    token = client.show(
        "Вхід інженера", "POST", "/auth/login", credentials, is_secret=True
    )["token"]
    user = {"Authorization": f"Bearer {token}"}
    device = {"X-Device-Key": DEMO_DEVICE_KEY}

    stands = client.show("Перелік стендів", "GET", "/stands", headers=user)
    approved = client.show(
        "Погоджені профілі", "GET", "/profiles?status=approved", headers=user
    )
    order = {
        "stand_id": stands["items"][0]["id"],
        "profile_id": approved["items"][0]["id"],
        "duration_seconds": 600,
    }
    run = client.show("Планування випробування", "POST", "/runs", order, user)
    client.show("Зайнятий стенд повторно не планується", "POST", "/runs", order, user)

    batch = {
        "measurements": [
            {
                "sequence": index,
                "elapsed_seconds": index * 5,
                "temperature": 50 - index,
                "humidity": 40,
                "current": 0.2,
                "fan_rpm": 1500,
                "duty": 60,
            }
            for index in range(2)
        ]
    }
    path = f"/device/runs/{run['id']}"
    client.show(
        "Пристрій передає вимірювання", "POST", f"{path}/measurements", batch, device
    )
    client.show(
        "Повторний пакет не створює дублікатів",
        "POST",
        f"{path}/measurements",
        batch,
        device,
    )
    client.show(
        "Завершення випробування", "POST", f"{path}/finish", {"aborted": False}, device
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", default="http://127.0.0.1:8080")
    parser.add_argument("--no-pause", action="store_true", help="не чекати на Enter")
    arguments = parser.parse_args()
    run_demo(DemoClient(arguments.server, not arguments.no_pause))


if __name__ == "__main__":
    main()
