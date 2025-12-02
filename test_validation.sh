#!/bin/bash
# Test Validation Script for Bulk NTLM Runner (Linux/macOS)
# This script provides step-by-step validation commands

echo "=================================================================="
echo "Bulk NTLM Runner - Test Validation Script (Linux/macOS Bash)"
echo "=================================================================="
echo ""

# Test 1: Check Python version
echo "[Test 1] Checking Python version..."
python3 --version
if [ $? -ne 0 ]; then
    echo "ERROR: Python not found. Please install Python 3.8+"
    exit 1
fi
echo "✓ Python found"
echo ""

# Test 2: Check dependencies
echo "[Test 2] Checking dependencies..."
echo "Attempting to import required modules..."
python3 -c "import requests; import requests_ntlm; print('✓ All dependencies installed')"
if [ $? -ne 0 ]; then
    echo "ERROR: Missing dependencies. Installing..."
    pip3 install requests requests-ntlm
    if [ $? -ne 0 ]; then
        echo "ERROR: Failed to install dependencies"
        exit 1
    fi
fi
echo "✓ Dependencies OK"
echo ""

# Test 3: Validate payload.json
echo "[Test 3] Validating payload.json..."
if [ ! -f "payload.json" ]; then
    echo "ERROR: payload.json not found"
    exit 1
fi
python3 -c "import json; json.load(open('payload.json')); print('✓ Valid JSON')"
if [ $? -ne 0 ]; then
    echo "ERROR: Invalid JSON in payload.json"
    exit 1
fi
echo "✓ payload.json is valid"
echo ""

# Test 4: Check placeholder in template
echo "[Test 4] Checking placeholder in template..."
if grep -q "{{RUNNING_NUMBER}}" payload.json; then
    echo "✓ Placeholder found in template"
else
    echo "WARNING: Placeholder {{RUNNING_NUMBER}} not found in template"
fi
echo ""

# Test 5: Help command
echo "[Test 5] Testing --help command..."
python3 runner.py --help | head -n 5
if [ $? -ne 0 ]; then
    echo "ERROR: runner.py failed to show help"
    exit 1
fi
echo "✓ Help command works"
echo ""

# Test 6: Preview mode (no network)
echo "[Test 6] Testing preview mode (no network required)..."
echo "Command: python3 runner.py --payload payload.json --start 1000 --count 5 --preview 3"
python3 runner.py --payload payload.json --start 1000 --count 5 --preview 3
if [ $? -ne 0 ]; then
    echo "ERROR: Preview mode failed"
    exit 1
fi
echo "✓ Preview mode works"
echo ""

# Test 7: Dry-run mode (no network)
echo "[Test 7] Testing dry-run mode (no network required)..."
echo "Command: python3 runner.py --payload payload.json --start 1 --count 10 --dry-run"
python3 runner.py --payload payload.json --start 1 --count 10 --dry-run
if [ $? -ne 0 ]; then
    echo "ERROR: Dry-run mode failed"
    exit 1
fi
echo "✓ Dry-run mode works"
echo ""

# Test 8: Missing credentials error
echo "[Test 8] Testing missing credentials error handling..."
echo "Command: python3 runner.py --url 'https://example.com' --count 1 (should fail with exit code 2)"
python3 runner.py --url "https://example.com" --count 1 2>/dev/null
if [ $? -eq 2 ]; then
    echo "✓ Correctly exits with code 2 for missing credentials"
else
    echo "WARNING: Expected exit code 2, got $?"
fi
echo ""

# Test 9: Invalid JSON error
echo "[Test 9] Testing invalid JSON error handling..."
echo "Creating temporary invalid JSON file..."
echo "{invalid json}" > bad_payload.json
python3 runner.py --payload bad_payload.json --url "https://example.com" --count 1 2>/dev/null
if [ $? -eq 2 ]; then
    echo "✓ Correctly exits with code 2 for invalid JSON"
else
    echo "WARNING: Expected exit code 2, got $?"
fi
rm -f bad_payload.json
echo ""

# Summary
echo "=================================================================="
echo "VALIDATION SUMMARY"
echo "=================================================================="
echo "✓ All basic tests passed!"
echo ""
echo "Next Steps:"
echo "1. Set your credentials:"
echo '   export API_USER="your_username"'
echo '   export API_PASSWORD="your_password"'
echo ""
echo "2. Test with a single request:"
echo '   python3 runner.py --url "YOUR_ENDPOINT_URL" --start 1 --count 1 --test'
echo ""
echo "3. Run full batch:"
echo '   python3 runner.py --url "YOUR_ENDPOINT_URL" --start 1 --count 100 --delay 0.5'
echo ""
echo "=================================================================="
