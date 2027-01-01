[CmdletBinding(SupportsShouldProcess)]
param([Parameter(Mandatory)][string]$Project)
$ErrorActionPreference = 'Stop'
$root = (Get-Item -LiteralPath $Project -Force).FullName
if (!(Test-Path -LiteralPath (Join-Path $root '.git'))) {throw 'Select a Git project root'}
$templates = @{
    'review-request.yml' = '.github/workflows/review-request.yml'
    'AGENTS.md' = 'AGENTS.md'
    'pull_request_template.md' = '.github/pull_request_template.md'
    'pr-review.yml' = '.github/workflows/pr-review.yml'
}
foreach ($item in $templates.GetEnumerator()) {
    $source = Join-Path $PSScriptRoot "templates/$($item.Key)"
    $target = Join-Path $root $item.Value
    if (Test-Path -LiteralPath $target) {Write-Warning "Preserving $target"; continue}
    if ($PSCmdlet.ShouldProcess($target, 'Install review template')) {
        [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($target))
        [IO.File]::Copy($source,$target,$false)
    }
}
