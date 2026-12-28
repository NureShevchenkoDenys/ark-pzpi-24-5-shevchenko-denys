# Порівнює поведінку застосунку до та після рефакторингу.
$ErrorActionPreference = "Stop"
$project = Join-Path $PSScriptRoot "Characterization.csproj"
$hashes = foreach ($subject in "before", "after") {
    $protocol = Join-Path $PSScriptRoot "protocol-$subject.txt"
    dotnet run --project $project --property:Subject=$subject -- $protocol
    if ($LASTEXITCODE -ne 0) { throw "Версія $subject не пройшла перевірку." }
    (Get-FileHash $protocol).Hash
}
if ($hashes[0] -ne $hashes[1]) { throw "Поведінка версій відрізняється." }
Write-Host "Поведінка збігається: $($hashes[0])"
