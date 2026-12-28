# CoolBench: бізнес-логіка й адміністрування сервера

Потрібен Python 3.12. Команди виконуються в цьому каталозі:

```powershell
python -m pip install --requirement requirements.txt
python manage.py seed-demo
python manage.py run --port 8080
```

Перевірка: `python -m unittest discover --start-directory tests --top-level-directory .`

Вебклієнт доступний за адресою `http://127.0.0.1:8080`. Демонстраційні облікові записи створює команда `seed-demo`.
