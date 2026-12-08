# Installs or updates the Hambot Aurora theme in the TeamSpeak 6 client (Windows):
# all three packages: Default (de.hambot.aurora), Fullscreen (de.hambot.aurora.full)
# and Everywhere (de.hambot.aurora.everywhere).
#
# TeamSpeak keeps using an older copy of a theme until it is restarted, so this
# replaces the installed folder completely. Afterwards close TeamSpeak completely
# and start it again; reloading the extensions in the settings is not enough.
#
# The new copy is prepared next to the installed one first and only swapped in
# once it is complete, so a failed copy never leaves you without the theme.

$ErrorActionPreference = 'Stop'

if ([string]::IsNullOrWhiteSpace($env:APPDATA)) {
    throw 'The APPDATA environment variable is empty, so the TeamSpeak folder cannot be found.'
}

$profileDir = Join-Path $env:APPDATA 'TeamSpeak\Default'
if (-not (Test-Path -LiteralPath $profileDir)) {
    throw "TeamSpeak profile folder not found: $profileDir`nStart TeamSpeak 6 once, close it, then run this again."
}

$extensions = Join-Path $profileDir 'extensions'
if (-not (Test-Path -LiteralPath $extensions)) {
    New-Item -ItemType Directory -Path $extensions | Out-Null
}

$names = @('de.hambot.aurora', 'de.hambot.aurora.full', 'de.hambot.aurora.everywhere')

# Check all packages first, so a problem stops the script before anything is replaced
foreach ($name in $names) {
    $source = Join-Path $PSScriptRoot $name
    if (-not (Test-Path -LiteralPath (Join-Path $source 'package.json'))) {
        throw "Theme folder not found next to this script: $source"
    }
    $target = Join-Path $extensions $name
    $sourceFull = (Resolve-Path -LiteralPath $source).ProviderPath.TrimEnd('\')
    if (Test-Path -LiteralPath $target) {
        $targetFull = (Resolve-Path -LiteralPath $target).ProviderPath.TrimEnd('\')
        if ($sourceFull -ieq $targetFull) {
            throw "The theme is already in the extensions folder ($target). Nothing to do: just restart TeamSpeak."
        }
    }
}

# Prepare all new copies next to their targets first. If one copy fails (disk full, a
# locked file), nothing is replaced yet and the half copies are removed again.
try {
    foreach ($name in $names) {
        foreach ($leftover in @(".$name.new", ".$name.old")) {
            $path = Join-Path $extensions $leftover
            if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path -Recurse -Force }
        }
        Copy-Item -LiteralPath (Join-Path $PSScriptRoot $name) -Destination (Join-Path $extensions ".$name.new") -Recurse
    }
} catch {
    foreach ($name in $names) {
        $path = Join-Path $extensions ".$name.new"
        if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path -Recurse -Force }
    }
    throw
}

# Then swap each one in
foreach ($name in $names) {
    $target = Join-Path $extensions $name
    $staging = Join-Path $extensions ".$name.new"
    $backup = Join-Path $extensions ".$name.old"

    if (Test-Path -LiteralPath $target) {
        Rename-Item -LiteralPath $target -NewName ".$name.old"
    }
    try {
        Rename-Item -LiteralPath $staging -NewName $name
    } catch {
        if (Test-Path -LiteralPath $backup) { Rename-Item -LiteralPath $backup -NewName $name }
        throw
    }
    if (Test-Path -LiteralPath $backup) {
        Remove-Item -LiteralPath $backup -Recurse -Force
    }

    $package = Get-Content -LiteralPath (Join-Path $target 'package.json') -Raw | ConvertFrom-Json
    Write-Output "$($package.name) $($package.version) installed to $target"
}
Write-Output 'Close TeamSpeak completely and start it again, then pick a "Hambot" theme under Settings > Appearance > User Theme.'
