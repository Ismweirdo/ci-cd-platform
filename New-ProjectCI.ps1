[CmdletBinding(SupportsShouldProcess)]
param(
    [Parameter(Mandatory)]
    [ValidateSet('python','java','frontend','graduation','docker')]
    [string]$Template,
    [Parameter(Mandatory)]
    [string]$Project
)
$ErrorActionPreference = 'Stop'
$root = (Get-Item -LiteralPath $Project -Force).FullName
if (!(Test-Path -LiteralPath (Join-Path $root '.git'))) {
    throw 'Choose the root of an initialized Git repository.'
}
$source = switch ($Template) {
    'python' { 'python-default' }
    'graduation' { 'python' }
    default { $Template.ToLowerInvariant() }
}
$inputFile = Join-Path $PSScriptRoot "examples/$source.yml"
$folder = Join-Path $root '.github/workflows'
$target = Join-Path $folder 'ci.yml'
foreach ($name in @('ci.yml','ci.yaml')) {
    if (Test-Path -LiteralPath (Join-Path $folder $name)) {
        throw "Existing CI configuration in $folder. Merge manually."
    }
}
if ($PSCmdlet.ShouldProcess($target, "Install $Template workflow")) {
    [void][IO.Directory]::CreateDirectory($folder)
    [IO.File]::Copy($inputFile, $target, $false)
    Write-Output "Created $target. Review inputs and open a pull request."
}
