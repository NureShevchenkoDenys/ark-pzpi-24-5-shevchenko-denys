# Збирає симулятор стенда та тести компілятором Microsoft C++.
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$output = Join-Path $root "build"
New-Item -ItemType Directory -Force $output | Out-Null

$installer = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$component = "Microsoft.VisualStudio.Component.VC.Tools.x86.x64"
$studio = & $installer -latest -products * -requires $component -property installationPath
if (-not $studio) { throw "Компілятор Microsoft C++ не знайдено." }
$env:PATH += ";$(Split-Path $installer)"
$environment = Join-Path $studio "VC\Auxiliary\Build\vcvars64.bat"

$flags = "/nologo /std:c++17 /EHsc /W4 /O2 /utf-8 /DNOMINMAX"
$core = "src\core\*.cpp"
$commands = @(
    "call `"$environment`" >nul",
    "cd /d `"$root`"",
    "cl $flags /Fobuild\ /Febuild\core_tests.exe tests\core_tests.cpp $core",
    "cl $flags /Fobuild\ /Febuild\simulator.exe src\simulator\*.cpp $core winhttp.lib"
)
cmd /c ($commands -join " && ")
if ($LASTEXITCODE -ne 0) { throw "Збирання завершилося з помилкою." }
& (Join-Path $output "core_tests.exe")
exit $LASTEXITCODE
