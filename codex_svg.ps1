param(
    [Parameter(Mandatory = $true)][string]$ImagePath,
    [Parameter(Mandatory = $true)][string]$PromptPath,
    [Parameter(Mandatory = $true)][string]$OutputPath,
    [Parameter(Mandatory = $true)][string]$Model
)

$ErrorActionPreference = 'Stop'
$prompt = [IO.File]::ReadAllText($PromptPath, [Text.Encoding]::UTF8)
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$codexArgs = @(
    'exec', '--ephemeral', '--skip-git-repo-check', '--sandbox', 'read-only', '-m', $Model,
    '-i', $ImagePath, '-o', $OutputPath, '-'
)
$prompt | & codex @codexArgs
exit $LASTEXITCODE
