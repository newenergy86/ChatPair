$ErrorActionPreference = "Stop"

# Keep one local bearer token across restarts. The token is not printed or copied.
if (-not $env:CHATPAIR_API_TOKEN) {
    $tokenDirectory = if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "ChatPair" } else { Join-Path $HOME ".chatpair" }
    New-Item -ItemType Directory -Force -Path $tokenDirectory | Out-Null
    $tokenPath = Join-Path $tokenDirectory "api_token"
    if (Test-Path $tokenPath) {
        $env:CHATPAIR_API_TOKEN = (Get-Content -Raw -Path $tokenPath).Trim()
    }
    if (-not $env:CHATPAIR_API_TOKEN) {
        $env:CHATPAIR_API_TOKEN = & .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
        [System.IO.File]::WriteAllText($tokenPath, $env:CHATPAIR_API_TOKEN, [System.Text.Encoding]::ASCII)
    }
}
if ($env:CHATPAIR_API_TOKEN.Length -lt 32) {
    throw "CHATPAIR_API_TOKEN must contain at least 32 characters."
}

Write-Host "ChatPair local control URL: http://127.0.0.1:8000/"
Write-Host "Access token loaded from local ChatPair configuration. Browser authentication is automatic."
Write-Host "Keep this terminal open while using ChatPair. Press Ctrl+C to stop."
& .\.venv\Scripts\python.exe -m uvicorn chatpair.main:app --host 127.0.0.1 --port 8000
