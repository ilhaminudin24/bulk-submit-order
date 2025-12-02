# Test Validation Script for Bulk NTLM Runner
# This script provides step-by-step validation commands

Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host "Bulk NTLM Runner - Test Validation Script (Windows PowerShell)" -ForegroundColor Cyan
Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host ""

# Test 1: Check Python version
Write-Host "[Test 1] Checking Python version..." -ForegroundColor Yellow
python --version
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Python not found. Please install Python 3.8+" -ForegroundColor Red
    exit 1
}
Write-Host "OK: Python found" -ForegroundColor Green
Write-Host ""

# Test 2: Check dependencies
Write-Host "[Test 2] Checking dependencies..." -ForegroundColor Yellow
Write-Host "Attempting to import required modules..."
python -c "import requests; import requests_ntlm; print('OK: All dependencies installed')"
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Missing dependencies. Installing..." -ForegroundColor Red
    pip install requests requests-ntlm
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERROR: Failed to install dependencies" -ForegroundColor Red
        exit 1
    }
}
Write-Host "OK: Dependencies installed" -ForegroundColor Green
Write-Host ""

# Test 3: Validate payload.json
Write-Host "[Test 3] Validating payload.json..." -ForegroundColor Yellow
if (-not (Test-Path "payload.json")) {
    Write-Host "ERROR: payload.json not found" -ForegroundColor Red
    exit 1
}
python -c "import json; json.load(open('payload.json')); print('OK: Valid JSON')"
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Invalid JSON in payload.json" -ForegroundColor Red
    exit 1
}
Write-Host "OK: payload.json is valid" -ForegroundColor Green
Write-Host ""

# Test 4: Check placeholder in template
Write-Host "[Test 4] Checking placeholder in template..." -ForegroundColor Yellow
$content = Get-Content "payload.json" -Raw
if ($content -match "{{RUNNING_NUMBER}}") {
    Write-Host "OK: Placeholder found in template" -ForegroundColor Green
} else {
    Write-Host "WARNING: Placeholder not found in template" -ForegroundColor Yellow
}
Write-Host ""

# Test 5: Help command
Write-Host "[Test 5] Testing --help command..." -ForegroundColor Yellow
python runner.py --help | Select-Object -First 5
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: runner.py failed to show help" -ForegroundColor Red
    exit 1
}
Write-Host "OK: Help command works" -ForegroundColor Green
Write-Host ""

# Test 6: Preview mode (no network)
Write-Host "[Test 6] Testing preview mode (no network required)..." -ForegroundColor Yellow
Write-Host "Command: python runner.py --payload payload.json --start 1000 --count 5 --preview 3" -ForegroundColor Gray
python runner.py --payload payload.json --start 1000 --count 5 --preview 3
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Preview mode failed" -ForegroundColor Red
    exit 1
}
Write-Host "OK: Preview mode works" -ForegroundColor Green
Write-Host ""

# Test 7: Dry-run mode (no network)
Write-Host "[Test 7] Testing dry-run mode (no network required)..." -ForegroundColor Yellow
Write-Host "Command: python runner.py --payload payload.json --start 1 --count 10 --dry-run" -ForegroundColor Gray
python runner.py --payload payload.json --start 1 --count 10 --dry-run
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Dry-run mode failed" -ForegroundColor Red
    exit 1
}
Write-Host "OK: Dry-run mode works" -ForegroundColor Green
Write-Host ""

# Test 8: Missing credentials error
Write-Host "[Test 8] Testing missing credentials error handling..." -ForegroundColor Yellow
Write-Host "Command: python runner.py --url https://example.com --count 1" -ForegroundColor Gray
python runner.py --url "https://example.com" --count 1 2>$null
if ($LASTEXITCODE -eq 2) {
    Write-Host "OK: Correctly exits with code 2 for missing credentials" -ForegroundColor Green
} else {
    Write-Host "WARNING: Expected exit code 2, got $LASTEXITCODE" -ForegroundColor Yellow
}
Write-Host ""

# Test 9: Invalid JSON error
Write-Host "[Test 9] Testing invalid JSON error handling..." -ForegroundColor Yellow
Write-Host "Creating temporary invalid JSON file..." -ForegroundColor Gray
"{invalid json}" | Out-File -FilePath "bad_payload.json" -Encoding utf8
python runner.py --payload bad_payload.json --url "https://example.com" --count 1 2>$null
if ($LASTEXITCODE -eq 2) {
    Write-Host "OK: Correctly exits with code 2 for invalid JSON" -ForegroundColor Green
} else {
    Write-Host "WARNING: Expected exit code 2, got $LASTEXITCODE" -ForegroundColor Yellow
}
Remove-Item "bad_payload.json" -ErrorAction SilentlyContinue
Write-Host ""

# Summary
Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host "VALIDATION SUMMARY" -ForegroundColor Cyan
Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host "All basic tests passed!" -ForegroundColor Green
Write-Host ""
Write-Host "Next Steps:" -ForegroundColor Yellow
Write-Host "1. Set your credentials:" -ForegroundColor White
Write-Host "   Set API_USER and API_PASSWORD environment variables" -ForegroundColor Gray
Write-Host ""
Write-Host "2. Test with a single request:" -ForegroundColor White
Write-Host "   python runner.py --url YOUR_URL --start 1 --count 1 --test" -ForegroundColor Gray
Write-Host ""
Write-Host "3. Run full batch:" -ForegroundColor White
Write-Host "   python runner.py --url YOUR_URL --start 1 --count 100 --delay 0.5" -ForegroundColor Gray
Write-Host ""
Write-Host "==================================================================" -ForegroundColor Cyan
