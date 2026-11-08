param(
    [Parameter(Position = 0)]
    [string]$MapFile,
    [string]$ElfFile,
    [string]$BaselineElfFile,
    [string]$BaselineMapFile,
    [string[]]$Object,
    [Nullable[int]]$CallerStackBytes,
    [Nullable[int]]$UnlinkedRtosRamBytes,
    [string]$Python = "python"
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
if (-not $ElfFile -or -not $BaselineElfFile) {
    throw "Linked ELF measurement requires -ElfFile and -BaselineElfFile; a map-only report cannot establish resource costs. See docs/guides/measurement.md."
}
$arguments = @((Join-Path $repoRoot 'tools/measure_resources.py'), $ElfFile, '--baseline', $BaselineElfFile)
if ($MapFile) { $arguments += @('--map', $MapFile) }
if ($BaselineMapFile) { $arguments += @('--baseline-map', $BaselineMapFile) }
foreach ($name in $Object) { $arguments += @('--object', $name) }
if ($null -ne $CallerStackBytes) { $arguments += @('--caller-stack-bytes', "$CallerStackBytes") }
if ($null -ne $UnlinkedRtosRamBytes) { $arguments += @('--unlinked-rtos-ram-bytes', "$UnlinkedRtosRamBytes") }
& $Python @arguments
exit $LASTEXITCODE
