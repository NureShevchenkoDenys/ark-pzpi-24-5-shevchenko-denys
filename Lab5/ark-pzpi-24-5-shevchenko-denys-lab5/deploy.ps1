# Розгортає серверну частину CoolBench на комп'ютері з Windows.
#
# Приклад: .\deploy.ps1 -Target C:\CoolBench -Demo
[CmdletBinding()]
param(
    [string]$Target = (Join-Path $env:LOCALAPPDATA "CoolBench"),
    [int]$Port = 8443,
    # Додає демонстраційних користувачів, стенд і погоджені профілі.
    [switch]$Demo,
    # Використовує вже встановлені бібліотеки Python замість завантаження.
    [switch]$Offline
)

$ErrorActionPreference = "Stop"
$source = Join-Path $PSScriptRoot "server"
$python = Join-Path $Target "venv\Scripts\python.exe"
$data = Join-Path $Target "data"

function Invoke-Checked {
    # Зупиняє розгортання, якщо зовнішня програма завершилася з помилкою.
    param([string]$Program, [string[]]$Arguments)
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Команда завершилася з кодом ${LASTEXITCODE}: $Program $Arguments"
    }
}

function Install-Application {
    Write-Host "1/4 Копіювання програми до $Target"
    New-Item -ItemType Directory -Force $Target, $data | Out-Null
    Copy-Item (Join-Path $source "*") $Target -Recurse -Force
}

function Install-Environment {
    Write-Host "2/4 Створення середовища Python"
    $options = @("-m", "venv", (Join-Path $Target "venv"))
    if ($Offline) { $options += @("--system-site-packages", "--without-pip") }
    Invoke-Checked "python" $options
    if (-not $Offline) {
        $requirements = Join-Path $Target "requirements.txt"
        Invoke-Checked $python @("-m", "pip", "install", "--requirement", $requirements)
    }
}

function Initialize-Database {
    Write-Host "3/4 Підготовка бази даних"
    $manage = Join-Path $Target "manage.py"
    if ($Demo) {
        Invoke-Checked $python @($manage, "seed-demo")
    }
    elseif (-not (Test-Path (Join-Path $data "coolbench.db"))) {
        $email = Read-Host "Електронна адреса адміністратора"
        Invoke-Checked $python @($manage, "create-admin", $email)
    }
}

function New-StartScript {
    Write-Host "4/4 Створення сценарію запуску"
    $lines = @(
        '$env:COOLBENCH_DATA_DIR = Join-Path $PSScriptRoot "data"',
        '$python = Join-Path $PSScriptRoot "venv\Scripts\python.exe"',
        "& `$python (Join-Path `$PSScriptRoot 'manage.py') run --https --port $Port"
    )
    Set-Content (Join-Path $Target "start.ps1") $lines -Encoding UTF8
}

$env:COOLBENCH_DATA_DIR = $data
$env:PYTHONUTF8 = "1"
Install-Application
Install-Environment
Initialize-Database
New-StartScript
Write-Host "Готово. Запуск: $(Join-Path $Target 'start.ps1'), адреса: https://127.0.0.1:$Port"
