param(
    [string[]]$Source,
    [string]$ElfFile,
    [switch]$SourceOnly,
    [string[]]$AllocationName,
    [string]$Python = "python"
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$arguments = @((Join-Path $repoRoot 'tools/audit_allocations.py'))
if (-not $Source) { $arguments += '--compatibility-v1' }
foreach ($path in $Source) { $arguments += @('--source', $path) }
foreach ($name in $AllocationName) { $arguments += @('--allocation-name', $name) }
if ($ElfFile) { $arguments += @('--elf', $ElfFile) }
# The historical no-argument invocation remains explicitly source-only in JSON.
if ($SourceOnly -or -not $ElfFile) { $arguments += '--source-only' }
& $Python @arguments
exit $LASTEXITCODE
