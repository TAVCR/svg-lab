param([switch]$Persistent, [string]$RequestPath, [string]$ResponsePath, [string]$LlamaRoot = $env:QWEN_LLAMA_ROOT)
$ErrorActionPreference = 'Stop'
if ([string]::IsNullOrWhiteSpace($LlamaRoot)) {
    $LlamaRoot = Join-Path $PSScriptRoot 'models\llama.cpp'
    if (!(Test-Path -LiteralPath $LlamaRoot)) {
        $LlamaRoot = Join-Path (Split-Path $PSScriptRoot) 'LLAMA-CPP'
    }
}
$root = $LlamaRoot
$model = Join-Path $root 'models\qwen4-35b-a3b'
$exe = Join-Path $root 'bin-q4\llama-server.exe'
$port = 18766
$url = "http://127.0.0.1:$port"
if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) {
    throw 'El puerto local de SVG LAB para Qwen4 está ocupado.'
}
$weights = Join-Path $model 'Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf'
$projector = Join-Path $model 'mmproj-F16.gguf'
foreach ($required in @($exe, $weights, $projector)) {
    if (!(Test-Path -LiteralPath $required -PathType Leaf)) { throw "Configure QWEN_LLAMA_ROOT. Missing $required" }
}
$serverArgs = @('-m', ('"' + $weights + '"'), '--mmproj', ('"' + $projector + '"'),
    '--host', '127.0.0.1', '--port', $port, '-c', '8192', '-np', '1', '-ngl', '99',
    '--n-cpu-moe', '20', '--override-tensor', 'per_layer_token_embd.weight=CPU',
    '--reasoning-format', 'deepseek', '--batch-size', '512', '--ubatch-size', '128', '--jinja')
$folder = Split-Path -LiteralPath $RequestPath
$server = Start-Process -FilePath $exe -ArgumentList $serverArgs -WindowStyle Hidden -PassThru -WorkingDirectory (Split-Path $exe) -RedirectStandardOutput (Join-Path $folder 'qwen.stdout.log') -RedirectStandardError (Join-Path $folder 'qwen.stderr.log')
try {
    $deadline = [DateTime]::UtcNow.AddMinutes(5)
    do {
        if ($server.HasExited) { throw 'llama.cpp no pudo cargar Qwen4. Consulta qwen.stderr.log.' }
        try { $ready = (Invoke-RestMethod "$url/health" -TimeoutSec 2).status -eq 'ok' } catch { $ready = $false }
        if (!$ready) { Start-Sleep -Milliseconds 750 }
    } while (!$ready -and [DateTime]::UtcNow -lt $deadline)
    if (!$ready) { throw 'Qwen4 no terminó de cargar en cinco minutos.' }
    do {
        if ($Persistent) {
            $line = [Console]::ReadLine()
            if (!$line) { break }
            $paths = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($line)) | ConvertFrom-Json
            $RequestPath = $paths[0]
            $ResponsePath = $paths[1]
        }
        if ($server.HasExited) { throw 'Local server stopped' }
        $reply = Invoke-WebRequest "$url/v1/chat/completions" -UseBasicParsing -MaximumRedirection 0 -Method Post -ContentType 'application/json' -InFile $RequestPath -TimeoutSec 600
        [IO.File]::WriteAllText($ResponsePath, [string]$reply.Content)
        if ($Persistent) { [Console]::WriteLine('OK') }
    } while ($Persistent)
} finally {
    if (!$server.HasExited) { Stop-Process -Id $server.Id -Force }
}
