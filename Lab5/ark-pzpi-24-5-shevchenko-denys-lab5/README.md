# CoolBench: розгортання та демонстрація

```powershell
.\deploy.ps1 -Target C:\CoolBench -Demo
C:\CoolBench\start.ps1
```

Після запуску вебклієнт доступний за адресою `https://127.0.0.1:8443`.
Клієнт пристрою міститься в каталозі `Lab4`; його симулятор потрібно запустити до початку серії:

```powershell
python demo_series.py --certificate C:\CoolBench\data\server.crt --password <пароль> --duration 600
```

Демонстраційний пароль показує команда розгортання з параметром `-Demo`.
Демонстраційні облікові записи не можна використовувати на відкритому сервері.
