# -*- coding: utf-8 -*-
<#
.SYNOPSIS
    Подставляет боевой домен в index.html: canonical, Open Graph и JSON-LD.

.DESCRIPTION
    В исходнике везде стоит учебный домен https://mirana.example.
    Скрипт заменяет его на ваш и делает og:image абсолютным — этого требуют
    Telegram, VK и остальные превью-краулеры.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\scripts\set-domain.ps1 -Domain "https://mirana-iv2026.waw0.amvera.tech"

.EXAMPLE
    # посмотреть, что изменится, ничего не записывая
    powershell -ExecutionPolicy Bypass -File .\scripts\set-domain.ps1 -Domain "https://mirana.example" -DryRun
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$Domain,

    [switch]$DryRun
)

$ErrorActionPreference = "Stop"

$domain = $Domain.Trim().TrimEnd('/')
if ($domain -notmatch '^https://[a-zA-Z0-9\.\-]+$') {
    throw "Домен должен быть в виде https://имя-домена.ру (без пути и без слэша на конце)."
}

$root = Split-Path -Parent $PSScriptRoot
if (-not $root) { $root = (Get-Location).Path }
$file = Join-Path $root "index.html"

if (-not (Test-Path $file)) {
    throw "Не найден index.html рядом с папкой scripts: $file"
}

$html = [System.IO.File]::ReadAllText($file, [System.Text.Encoding]::UTF8)
$original = $html

# 1. Демонстрационный домен → боевой (canonical, og:url, JSON-LD)
$count = ([regex]::Matches($html, [regex]::Escape("https://mirana.example"))).Count
$html = $html.Replace("https://mirana.example", $domain)

# 2. og:image должен быть абсолютным
if ($html -match '<meta property="og:image" content="(?!https?://)([^"]+)">') {
    $rel = $Matches[1]
    $html = $html -replace '<meta property="og:image" content="(?!https?://)([^"]+)">',
                           ('<meta property="og:image" content="' + $domain + '/' + $rel + '">')
    $ogFixed = $true
} else {
    $ogFixed = $false
}

Write-Host ""
Write-Host "Файл:        $file"
Write-Host "Домен:       $domain"
Write-Host "Заменено:    $count вхождений https://mirana.example"
Write-Host "og:image:    $(if ($ogFixed) { 'сделан абсолютным' } else { 'уже абсолютный или не найден' })"

if ($html -eq $original) {
    Write-Host "Изменений нет — домен уже стоит." -ForegroundColor Yellow
    return
}

if ($DryRun) {
    Write-Host "Режим -DryRun: файл не изменён." -ForegroundColor Yellow
    return
}

[System.IO.File]::WriteAllText($file, $html, (New-Object System.Text.UTF8Encoding($false)))
Write-Host "Готово. Проверьте первые 20 строк файла и закоммитьте изменение." -ForegroundColor Green
