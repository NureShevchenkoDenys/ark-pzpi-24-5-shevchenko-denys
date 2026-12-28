# CoolBench: база даних і програмний інтерфейс сервера

Потрібен Python 3.12. Команди виконуються в цьому каталозі:

```powershell
python -m pip install --requirement requirements.txt
python manage.py seed-demo
python manage.py run --port 8080
```

Перевірка: `python -m unittest discover --start-directory tests --top-level-directory .`

Стан сервера показує адреса `http://127.0.0.1:8080/api/v1/health`.

Коли сервер працює, команда `python demo_api.py` в іншому вікні послідовно показує основні запити.
