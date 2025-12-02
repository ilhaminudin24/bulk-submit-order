# Config File Usage Guide

## Overview

The `runner.py` script now supports loading default values from a JSON configuration file using the `--config` argument. This makes it easier to manage common settings without typing them every time.

## How It Works

1. **Config File**: Create a JSON file (e.g., `config.json`) with your default settings
2. **CLI Override**: Any argument provided on the command line will override the config file value
3. **Priority**: CLI arguments > Config file > Built-in defaults

## Example Config File

```json
{
    "url": "https://couture.dfi-ikea.co.id:12048/UAT236/api/k3/eCom/v1.0/dfeCommOrders?$expand=dfeCommOrderLines,dfeCommOrderServices,dfeCommServiceOrderItems,dfeCommPayments",
    "username": "MVBC_Service",
    "password": "P@ssw0rd90!",
    "domain": "DFIIKID",
    "company": "Store 236",
    "timeout": 30,
    "retries": 3,
    "backoff": 2,
    "delay": 0.5,
    "payload": "payload.json",
    "start": 1,
    "count": 10,
    "log_file": "logs.jsonl"
}
```

## Usage Examples

### Use Case A: Everything from Config
```bash
python runner.py --config config.json --dry-run
```
This will use all values from `config.json`.

### Use Case B: Config + CLI Override
```bash
python runner.py --config config.json --start 5000 --count 100
```
This will:
- Load all settings from `config.json`
- Override `start` with `5000` (instead of `1` from config)
- Override `count` with `100` (instead of `10` from config)
- Keep all other values from config (url, username, password, etc.)

### Use Case C: Override URL for Testing
```bash
python runner.py --config config.json --url "https://test-server.example.com/api" --count 5
```
This will use the test URL instead of the production URL from config.

### Use Case D: Preview Mode with Config
```bash
python runner.py --config config.json --preview 3
```
Shows first 3 payloads using settings from config file.

## Supported Config Keys

All CLI arguments can be specified in the config file. Use the same names as the CLI flags (without the `--` prefix):

| Config Key | CLI Argument | Description |
|------------|--------------|-------------|
| `url` | `--url` | Endpoint URL |
| `count` | `--count` | Number of requests |
| `start` | `--start` | Starting number |
| `payload` | `--payload` | Payload template file |
| `username` | `--username` | NTLM username |
| `password` | `--password` | NTLM password |
| `domain` | `--domain` | NTLM domain |
| `company` | `--company` | Company header value |
| `timeout` | `--timeout` | Request timeout (seconds) |
| `delay` | `--delay` | Delay between requests (seconds) |
| `retries` | `--retries` | Retry attempts |
| `backoff` | `--backoff` | Backoff time (seconds) |
| `log_file` | `--log-file` | Log output file |
| `verify_tls` | `--no-verify-tls` | TLS verification (true/false) |
| `replace_field` | `--replace-field` | Field name to replace |
| `placeholder` | `--placeholder` | Placeholder string |

## Benefits

1. **Convenience**: No need to type long URLs and credentials every time
2. **Security**: Store credentials in config file (keep it secure, don't commit to git!)
3. **Flexibility**: Easily switch between environments (dev, staging, prod)
4. **Override**: CLI arguments always take precedence for quick changes

## Security Note

⚠️ **Important**: The config file contains sensitive credentials. 

- Do NOT commit `config.json` to version control
- Add `config.json` to `.gitignore`
- Restrict file permissions: `chmod 600 config.json` (Linux/macOS)
- Consider using environment variables for production

## Multiple Configs

You can create multiple config files for different environments:

```bash
# Development
python runner.py --config config.dev.json

# Staging
python runner.py --config config.staging.json

# Production
python runner.py --config config.prod.json
```

## Validation

The config file is loaded BEFORE argument validation, so:
- Invalid JSON will cause an error
- Missing required fields (if not provided via CLI) will be caught during validation
- Config file not found will cause an error

## Example Workflow

1. Create `config.json` with your common settings
2. Test with dry-run: `python runner.py --config config.json --dry-run`
3. Preview payloads: `python runner.py --config config.json --preview 3`
4. Run with overrides: `python runner.py --config config.json --start 5000 --count 100`
