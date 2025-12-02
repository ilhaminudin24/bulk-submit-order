# Bulk NTLM Runner

Production-ready Python command-line tool for sending sequential NTLM-authenticated POST requests with incrementing order numbers.

## Features

- ✅ Sequential HTTP POST requests with NTLM authentication
- ✅ JSON payload template with configurable placeholder replacement
- ✅ Exponential backoff retry logic for transient failures
- ✅ Comprehensive JSONL logging with detailed metrics
- ✅ Dry-run, preview, and test modes for validation
- ✅ Configurable delays, timeouts, and retry strategies
- ✅ TLS verification enabled by default (safety first)
- ✅ Windows and Linux compatible

## Installation

### Prerequisites

- Python 3.8 or higher (Python 3.10+ recommended)
- pip package manager

### Install Dependencies

```bash
pip install requests requests-ntlm
```

Optional (for environment variable management):
```bash
pip install python-dotenv
```

## Configuration

### Credentials

You can provide NTLM credentials in two ways:

**Option 1: Command-line arguments**
```bash
python runner.py --username myuser --password mypass ...
```

**Option 2: Environment variables** (recommended for security)

**Windows PowerShell:**
```powershell
$env:API_USER = "myuser"
$env:API_PASSWORD = "mypass"
```

**Linux/macOS Bash:**
```bash
export API_USER="myuser"
export API_PASSWORD="mypass"
```

**Option 3: Config file** (NEW - most convenient!)

Create a `config.json` file with all your settings:
```json
{
    "url": "https://your-api-endpoint.com/orders",
    "username": "myuser",
    "password": "mypass",
    "domain": "DFIIKID",
    "company": "Store 236",
    "start": 1,
    "count": 100,
    "delay": 0.5
}
```

Then run with:
```bash
python runner.py --config config.json
```

**CLI arguments always override config file values:**
```bash
# Use config.json but override count and start
python runner.py --config config.json --start 5000 --count 200
```

See [CONFIG_USAGE.md](CONFIG_USAGE.md) for detailed config file documentation.


**Windows PowerShell:**
```powershell
$env:API_USER = "myuser"
$env:API_PASSWORD = "mypass"
```

**Linux/macOS Bash:**
```bash
export API_USER="myuser"
export API_PASSWORD="mypass"
```

**Using .env file** (requires `python-dotenv`):
```
API_USER=myuser
API_PASSWORD=mypass
```

### Payload Template

Create a `payload.json` file with your JSON structure. Use the placeholder `{{RUNNING_NUMBER}}` (or custom placeholder) where you want the running number inserted:

```json
{
  "eCommOrderNo": "{{RUNNING_NUMBER}}",
  "orderDate": "2025-12-02",
  "customerName": "Sample Customer"
}
```

The tool will replace `{{RUNNING_NUMBER}}` with sequential numbers (e.g., 1, 2, 3...).

## Usage

### Basic Syntax

```bash
python runner.py --url <ENDPOINT_URL> --count <NUMBER_OF_REQUESTS> [OPTIONS]
```

### Common Options

| Option | Description | Default |
|--------|-------------|---------|
| `--url` | Full endpoint URL (required) | - |
| `--count` | Number of requests to send (required) | - |
| `--start` | Starting running number | 1 |
| `--payload` | Path to payload template file | `payload.json` |
| `--username` | NTLM username | `$API_USER` env var |
| `--password` | NTLM password | `$API_PASSWORD` env var |
| `--domain` | NTLM domain | `DFIIKID` |
| `--company` | Value for `company` HTTP header | `Store 236` |
| `--timeout` | Per-request timeout (seconds) | 30 |
| `--delay` | Delay between requests (seconds) | 0 |
| `--retries` | Retry attempts for failures | 3 |
| `--backoff` | Base backoff time (seconds) | 2 |
| `--log-file` | Output log file path | `logs.jsonl` |
| `--no-verify-tls` | Disable TLS certificate verification | (verify enabled) |

### Special Modes

| Option | Description |
|--------|-------------|
| `--dry-run` | Generate payloads but don't send requests |
| `--preview N` | Show first N generated payloads and exit |
| `--test` | Send only the first request and show response |
| `--check-connection` | Test endpoint connectivity (DNS, TCP, NTLM) and exit |

## Examples

### 1. Preview Mode (No Network Requests)

Preview the first 3 payloads that would be generated:

```bash
python runner.py --payload payload.json --start 1000 --count 100 --preview 3
```

### 2. Dry-Run Mode

Validate configuration without sending requests:

```bash
python runner.py --url "https://api.example.com/orders" --start 1 --count 50 --dry-run
```

### 3. Connection Check (NEW!)

Test endpoint connectivity before running bulk requests:

```bash
python runner.py --config config.json --check-connection
```

This performs:
- DNS resolution check
- TCP connectivity test  
- NTLM authentication handshake

See [CONNECTION_CHECK.md](CONNECTION_CHECK.md) for detailed documentation.

### 4. Test Mode (Single Request)

Send one request to verify connectivity and authentication:

**Windows PowerShell:**
```powershell
python runner.py `
  --url "https://couture.dfi-ikea.co.id:12048/UAT236/api/k3/eCom/v1.0/dfeCommOrders?`$expand=..." `
  --start 1 --count 1 --test `
  --username $env:API_USER --password $env:API_PASSWORD `
  --domain DFIIKID --company "Store 236"
```

**Linux/macOS Bash:**
```bash
python runner.py \
  --url "https://couture.dfi-ikea.co.id:12048/UAT236/api/k3/eCom/v1.0/dfeCommOrders?\$expand=..." \
  --start 1 --count 1 --test \
  --username $API_USER --password $API_PASSWORD \
  --domain DFIIKID --company "Store 236"
```

### 4. Full Production Run

Send 100 sequential requests with retry logic and delays:

**Windows PowerShell:**
```powershell
python runner.py `
  --url "https://couture.dfi-ikea.co.id:12048/UAT236/api/k3/eCom/v1.0/dfeCommOrders?`$expand=..." `
  --start 5000 --count 100 `
  --username $env:API_USER --password $env:API_PASSWORD `
  --domain DFIIKID --company "Store 236" `
  --timeout 30 --retries 3 --backoff 2 --delay 0.5 `
  --log-file logs.jsonl
```

**Linux/macOS Bash:**
```bash
python runner.py \
  --url "https://couture.dfi-ikea.co.id:12048/UAT236/api/k3/eCom/v1.0/dfeCommOrders?\$expand=..." \
  --start 5000 --count 100 \
  --username $API_USER --password $API_PASSWORD \
  --domain DFIIKID --company "Store 236" \
  --timeout 30 --retries 3 --backoff 2 --delay 0.5 \
  --log-file logs.jsonl
```

### 5. Disable TLS Verification (Development Only)

⚠️ **Warning:** Only use in development/testing environments!

```bash
python runner.py --url "https://..." --count 10 --no-verify-tls
```

## Output and Logging

### Console Output

The tool provides real-time progress updates:

```
2025-12-02 14:30:00 - INFO - Starting bulk requests: 100 requests, order numbers 5000 to 5099
2025-12-02 14:30:00 - INFO - Endpoint: https://api.example.com/orders
2025-12-02 14:30:01 - INFO - [1/100] Sending request for order_no=5000...
2025-12-02 14:30:02 - INFO - [1/100] SUCCESS - Status 201, 1234ms, 1 attempt(s)
...
```

### Log File Format (JSONL)

Each request generates one JSON line in `logs.jsonl`:

```json
{
  "run_index": 1,
  "order_no": 5000,
  "status_code": 201,
  "success": true,
  "duration_ms": 1234,
  "attempts": 1,
  "response_body": "{\"id\":\"12345\",\"status\":\"created\"}",
  "error": null,
  "timestamp": "2025-12-02T07:30:02.123456Z"
}
```

### Analyzing Logs

**View all logs:**
```bash
cat logs.jsonl
```

**Pretty-print a single entry:**
```bash
head -n 1 logs.jsonl | python -m json.tool
```

**Count successes:**
```bash
# Linux/macOS
grep '"success": true' logs.jsonl | wc -l

# Windows PowerShell
(Select-String -Path logs.jsonl -Pattern '"success": true').Count
```

**Extract failed requests:**
```bash
# Linux/macOS
grep '"success": false' logs.jsonl

# Windows PowerShell
Select-String -Path logs.jsonl -Pattern '"success": false'
```

## Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Success - at least one request succeeded |
| 2 | Input/argument error (invalid parameters, missing credentials, bad JSON) |
| 3 | NTLM authentication failure (401 errors) |
| 4 | Fatal runtime error (unhandled exception) |

## Troubleshooting

### Authentication Failures (401)

**Problem:** Receiving 401 Unauthorized errors

**Solutions:**
1. Verify credentials are correct
2. Check domain name (default: `DFIIKID`)
3. Ensure username format is correct (don't include domain in username)
4. Try with `--test` mode first to isolate the issue

```bash
python runner.py --url "..." --count 1 --test --username myuser --password mypass --domain DFIIKID
```

### TLS Certificate Errors

**Problem:** SSL certificate verification failures

**Solutions:**
1. **Recommended:** Install proper certificates on your system
2. **Development only:** Use `--no-verify-tls` flag (not recommended for production)

```bash
python runner.py --url "..." --count 10 --no-verify-tls
```

### Connection Timeouts

**Problem:** Requests timing out

**Solutions:**
1. Increase timeout: `--timeout 60`
2. Increase retry attempts: `--retries 5`
3. Increase backoff time: `--backoff 3`
4. Check network connectivity to the endpoint

### Duplicate Order Numbers

**Problem:** Server returns 409 Conflict or duplicate errors

**Solutions:**
1. Use a different `--start` value to avoid overlapping ranges
2. Check logs to see which order numbers were already used
3. The tool will log these as failures and continue

### Missing Placeholder in Template

**Problem:** Warning that placeholder not found

**Solutions:**
1. Verify `payload.json` contains `{{RUNNING_NUMBER}}` exactly as a string value
2. Use custom placeholder: `--placeholder "MY_CUSTOM_PLACEHOLDER"`
3. Ensure the placeholder is a complete string value, not embedded in another string

### Import Errors

**Problem:** `ModuleNotFoundError: No module named 'requests_ntlm'`

**Solution:**
```bash
pip install requests requests-ntlm
```

## Advanced Usage

### Custom Placeholder

Use a different placeholder string:

```bash
python runner.py --placeholder "ORDER_ID_HERE" --url "..." --count 10
```

Your `payload.json` should use:
```json
{
  "orderId": "ORDER_ID_HERE"
}
```

### Custom Headers

To add custom headers, modify the `headers` dictionary in `runner.py` around line 440:

```python
headers = {
    'Content-Type': 'application/json',
    'company': args.company,
    'X-Custom-Header': 'custom-value'  # Add your custom headers here
}
```

### Different Starting Number

Start from order number 5000:

```bash
python runner.py --url "..." --start 5000 --count 100
```

This generates order numbers: 5000, 5001, 5002, ..., 5099

## Best Practices

1. **Always test first:** Use `--test` mode before full runs
2. **Use environment variables:** Don't hardcode credentials in scripts
3. **Enable TLS verification:** Only disable for development/testing
4. **Monitor logs:** Check `logs.jsonl` for failures and retry patterns
5. **Use delays for production:** Add `--delay 0.5` to avoid overwhelming servers
6. **Start with small batches:** Test with `--count 10` before running hundreds
7. **Keep logs:** Archive log files for audit trails and debugging

## License

This tool is provided as-is for internal use.

## Support

For issues or questions, refer to the inline code documentation in `runner.py`.
"# bulk-submit-order" 
