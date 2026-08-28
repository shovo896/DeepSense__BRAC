$ErrorActionPreference = 'SilentlyContinue'

function Get-DirSizeBytes {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return 0 }
    return (Get-ChildItem -LiteralPath $Path -Force -File -Recurse -ErrorAction SilentlyContinue |
        Measure-Object Length -Sum).Sum
}

function Clear-AllowedChildren {
    param(
        [string]$Path,
        [string[]]$AllowedRoots
    )

    if (-not (Test-Path -LiteralPath $Path)) { return 0 }

    $resolved = (Resolve-Path -LiteralPath $Path -ErrorAction SilentlyContinue).Path
    if (-not $resolved) { return 0 }

    $isAllowed = $false
    foreach ($root in $AllowedRoots) {
        if ($resolved.StartsWith($root, [System.StringComparison]::OrdinalIgnoreCase)) {
            $isAllowed = $true
            break
        }
    }
    if (-not $isAllowed) {
        Write-Host "SKIP outside allowlist: $resolved"
        return 0
    }

    $before = Get-DirSizeBytes $resolved

    Get-ChildItem -LiteralPath $resolved -Force -File -Recurse -ErrorAction SilentlyContinue |
        Remove-Item -Force -ErrorAction SilentlyContinue

    Get-ChildItem -LiteralPath $resolved -Force -Directory -Recurse -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending |
        ForEach-Object {
            if (-not (Get-ChildItem -LiteralPath $_.FullName -Force -ErrorAction SilentlyContinue)) {
                Remove-Item -LiteralPath $_.FullName -Force -ErrorAction SilentlyContinue
            }
        }

    $after = Get-DirSizeBytes $resolved
    return [math]::Max(0, $before - $after)
}

function Clear-DuplicateFilesInCaches {
    param(
        [string[]]$Roots,
        [string[]]$AllowedRoots
    )

    $freed = 0
    foreach ($root in $Roots) {
        if (-not (Test-Path -LiteralPath $root)) { continue }
        $resolved = (Resolve-Path -LiteralPath $root -ErrorAction SilentlyContinue).Path
        if (-not $resolved) { continue }

        $isAllowed = $false
        foreach ($allowed in $AllowedRoots) {
            if ($resolved.StartsWith($allowed, [System.StringComparison]::OrdinalIgnoreCase)) {
                $isAllowed = $true
                break
            }
        }
        if (-not $isAllowed) { continue }

        $groups = Get-ChildItem -LiteralPath $resolved -Force -File -Recurse -ErrorAction SilentlyContinue |
            Where-Object { $_.Length -gt 0 } |
            Group-Object Length |
            Where-Object { $_.Count -gt 1 }

        foreach ($group in $groups) {
            $hashGroups = $group.Group |
                Get-FileHash -Algorithm SHA256 -ErrorAction SilentlyContinue |
                Group-Object Hash |
                Where-Object { $_.Count -gt 1 }

            foreach ($hashGroup in $hashGroups) {
                $files = $hashGroup.Group | Sort-Object Path
                $files | Select-Object -Skip 1 | ForEach-Object {
                    $item = Get-Item -LiteralPath $_.Path -ErrorAction SilentlyContinue
                    if ($item) {
                        $len = $item.Length
                        Remove-Item -LiteralPath $item.FullName -Force -ErrorAction SilentlyContinue
                        if (-not (Test-Path -LiteralPath $item.FullName)) {
                            $freed += $len
                        }
                    }
                }
            }
        }
    }
    return $freed
}

$local = [Environment]::GetFolderPath('LocalApplicationData')
$roaming = [Environment]::GetFolderPath('ApplicationData')
$temp = [IO.Path]::GetTempPath().TrimEnd('\')

function Add-ExistingChildTargets {
    param(
        [string]$Base,
        [string[]]$RelativePaths
    )

    if (-not (Test-Path -LiteralPath $Base)) { return @() }

    $results = @()
    Get-ChildItem -LiteralPath $Base -Force -Directory -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -eq 'Default' -or $_.Name -like 'Profile *' } |
        ForEach-Object {
            foreach ($rel in $RelativePaths) {
                $candidate = Join-Path $_.FullName $rel
                if (Test-Path -LiteralPath $candidate) {
                    $results += $candidate
                }
            }
        }
    return $results
}

$browserCacheTargets = @()
$browserCacheTargets += Add-ExistingChildTargets "$local\Google\Chrome\User Data" @(
    'Cache',
    'Cache\Cache_Data',
    'Code Cache',
    'GPUCache',
    'Service Worker\CacheStorage',
    'Service Worker\ScriptCache',
    'IndexedDB\https_web.whatsapp.com_0.indexeddb.leveldb'
)
$browserCacheTargets += Add-ExistingChildTargets "$local\Microsoft\Edge\User Data" @(
    'Cache',
    'Cache\Cache_Data',
    'Code Cache',
    'GPUCache',
    'Service Worker\CacheStorage',
    'Service Worker\ScriptCache',
    'IndexedDB\https_web.whatsapp.com_0.indexeddb.leveldb'
)

$postmanCacheTargets = @()
if (Test-Path -LiteralPath "$roaming\Postman\Partitions") {
    Get-ChildItem -LiteralPath "$roaming\Postman\Partitions" -Force -Directory -ErrorAction SilentlyContinue |
        ForEach-Object {
            $postmanCacheTargets += Join-Path $_.FullName 'Cache'
            $postmanCacheTargets += Join-Path $_.FullName 'Service Worker\CacheStorage'
        }
}

$codeWebStorageTargets = @()
if (Test-Path -LiteralPath "$roaming\Code\WebStorage") {
    Get-ChildItem -LiteralPath "$roaming\Code\WebStorage" -Force -Directory -ErrorAction SilentlyContinue |
        ForEach-Object {
            $codeWebStorageTargets += Join-Path $_.FullName 'CacheStorage'
        }
}

$vsPackageCacheTargets = @()
if (Test-Path -LiteralPath "$local\Microsoft\VisualStudio") {
    Get-ChildItem -LiteralPath "$local\Microsoft\VisualStudio" -Force -Directory -ErrorAction SilentlyContinue |
        ForEach-Object {
            $vsPackageCacheTargets += Join-Path $_.FullName 'PackageCache'
        }
}

$candidateRoots = @(
    "$local\Temp",
    "$local\pip\Cache",
    "$local\npm-cache",
    "$local\node-gyp\Cache",
    "$local\Pub\Cache",
    "$local\NuGet\v3-cache",
    "$local\Arduino15\cache",
    "$local\AMD\DxCache",
    "$local\Microsoft\Windows\WebCache",
    "$local\Microsoft\Edge\User Data\component_crx_cache",
    "$local\Microsoft\Edge\User Data\extensions_crx_cache",
    "$local\Google\Chrome\User Data\component_crx_cache",
    "$local\Microsoft\Olk\EBWebView\Default\Cache",
    "$local\Microsoft\Olk\EBWebView\Default\Code Cache",
    "$local\Microsoft\Olk\EBWebView\Default\GPUCache",
    "$local\Microsoft\Olk\EBWebView\Default\Service Worker\CacheStorage",
    "$local\Microsoft\VisualStudio\WebView2Cache",
    "$local\MathWorks\ServiceHost\temp",
    "$local\MathWorks\ServiceHost\logs",
    "$roaming\MathWorks\MATLAB\R2026a\__mw_resources_mw__\qi_db\blkCache",
    "$local\puccinialin\puccinialin\Cache",
    "$local\Microsoft\OneDrive\logs",
    "$local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\Local\pip\cache",
    "$local\Packages\MicrosoftWindows.Client.CBS_cw5n1h2txyewy\AppData\CacheStorage",
    "$local\Packages\MicrosoftWindows.Client.CBS_cw5n1h2txyewy\LocalState\EBWebView\Default\Cache",
    "$local\Packages\MicrosoftWindows.Client.CBS_cw5n1h2txyewy\LocalState\EBWebView\Default\Code Cache",
    "$local\Packages\MicrosoftWindows.Client.CBS_cw5n1h2txyewy\LocalState\EBWebView\Default\Service Worker\CacheStorage",
    "$local\Packages\MicrosoftWindows.Client.WebExperience_cw5n1h2txyewy\LocalState\EBWebView\Default\Cache",
    "$local\Packages\MicrosoftWindows.Client.WebExperience_cw5n1h2txyewy\LocalState\EBWebView\Default\Code Cache",
    "$local\Packages\MicrosoftWindows.Client.WebExperience_cw5n1h2txyewy\LocalState\EBWebView\Default\Service Worker\CacheStorage",
    "$local\Packages\Microsoft.Copilot_8wekyb3d8bbwe\LocalState\EBWebView\Default\Service Worker\CacheStorage",
    "$local\Packages\Microsoft.Windows.Photos_8wekyb3d8bbwe\LocalState\EBWebView\Default\Cache",
    "$local\Discord\Cache",
    "$local\Discord\Code Cache",
    "$local\Discord\GPUCache",
    "$local\Discord\download",
    "$local\Discord\packages",
    "$local\Discord\app-1.0.9254",
    "$roaming\discord\Cache",
    "$roaming\discord\Code Cache",
    "$roaming\discord\GPUCache",
    "$roaming\discord\component_crx_cache",
    "$roaming\discord\logs",
    "$roaming\Code\Cache",
    "$roaming\Code\CachedData",
    "$roaming\Code\CachedExtensionVSIXs",
    "$roaming\Code\Code Cache",
    "$roaming\Code\GPUCache",
    "$roaming\Code\logs",
    "$roaming\Code\Service Worker\CacheStorage",
    "$roaming\Code\agent-host\sdk-cache",
    "$roaming\Code\User\workspaceStorage",
    "$roaming\Zoom\logs",
    "$roaming\Zoom\data\WebviewCache",
    "$roaming\Zoom\data\WebviewCacheX64",
    "$roaming\pgadmin4\Cache",
    "$roaming\pgadmin4\Code Cache",
    "$roaming\npm-cache",
    "$roaming\Sun\Java\Deployment\cache",
    "$local\Sun\Java\Deployment\cache",
    "$env:USERPROFILE\.cache",
    "$env:USERPROFILE\.gradle\caches",
    "$local\JetBrains\Rider2026.2\acp-agents",
    "$local\JetBrains\Rider2026.2\caches",
    "$local\JetBrains\Rider2026.2\index",
    "$local\JetBrains\Rider2026.2\log",
    "$local\JetBrains\Rider2026.2\tmp",
    "$local\JetBrains\Rider2026.2\jcef_cache_temp",
    "$local\JetBrains\Rider2026.2\semantic-search",
    "$local\JetBrains\Rider2026.2\full-line",
    "$local\JetBrains\Rider2026.2\resharper-host\temp",
    "$local\JetBrains\Rider2026.2\resharper-host\local\Transient\Rider\v262\ShellCaches"
) + $browserCacheTargets + $postmanCacheTargets + $codeWebStorageTargets + $vsPackageCacheTargets

$allowedRoots = $candidateRoots | ForEach-Object {
    if ($_ -and (Test-Path -LiteralPath $_)) {
        (Resolve-Path -LiteralPath $_ -ErrorAction SilentlyContinue).Path.TrimEnd('\')
    }
} | Select-Object -Unique | Where-Object { $_ }

$targets = $allowedRoots

$freeBefore = (Get-PSDrive C).Free
$totalFreed = 0

foreach ($target in $targets) {
    $freed = Clear-AllowedChildren -Path $target -AllowedRoots $allowedRoots
    if ($freed -gt 0) {
        $totalFreed += $freed
        Write-Host ("CLEARED {0:N2} GB  {1}" -f ($freed / 1GB), $target)
    }
}

$dupFreed = Clear-DuplicateFilesInCaches -Roots $targets -AllowedRoots $allowedRoots
$totalFreed += $dupFreed

$freeAfter = (Get-PSDrive C).Free
Write-Host ("Duplicate cache cleanup freed: {0:N2} GB" -f ($dupFreed / 1GB))
Write-Host ("Total measured freed: {0:N2} GB" -f ($totalFreed / 1GB))
Write-Host ("C free before: {0:N2} GB" -f ($freeBefore / 1GB))
Write-Host ("C free after:  {0:N2} GB" -f ($freeAfter / 1GB))
