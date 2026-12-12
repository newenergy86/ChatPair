$ErrorActionPreference = "Stop"

if (-not $env:CHATPAIR_API_TOKEN) {
    $env:CHATPAIR_API_TOKEN = & .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
}
if ($env:CHATPAIR_API_TOKEN.Length -lt 32) {
    throw "CHATPAIR_API_TOKEN must contain at least 32 characters."
}

Write-Host "ChatPair local control URL: http://127.0.0.1:8000/"
Write-Host "Paste this bearer token into the browser UI:"
Write-Host $env:CHATPAIR_API_TOKEN
try {
    Set-Clipboard -Value $env:CHATPAIR_API_TOKEN
    Write-Host "Bearer token copied to clipboard. Paste it into the browser with Ctrl+V."
} catch {
    Write-Host "Clipboard copy unavailable. Copy the token shown above manually."
}
Write-Host "Keep this terminal open while using ChatPair. Press Ctrl+C to stop."
& .\.venv\Scripts\python.exe -m uvicorn chatpair.main:app --host 127.0.0.1 --port 8000
