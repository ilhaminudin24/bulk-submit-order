# Bulk NTLM Runner - Quick Reference

## Installation
```bash
pip install requests requests-ntlm
```

## Basic Usage

### Preview Mode (No Network)
```bash
python runner.py --payload payload.json --start 1000 --count 5 --preview 3
```

### Dry-Run Mode (No Network)
```bash
python runner.py --payload payload.json --start 1 --count 10 --dry-run
```

### Test Mode (Single Request)
```bash
python runner.py --url "YOUR_ENDPOINT_URL" --start 1 --count 1 --test
```

### Production Run
```bash
# Set credentials first
$env:API_USER = "your_username"
$env:API_PASSWORD = "your_password"

# Run bulk requests
python runner.py --url "YOUR_ENDPOINT_URL" --start 5000 --count 100 --delay 0.5
```

## Common Flags

| Flag | Description | Default |
|------|-------------|---------|
| `--url` | Endpoint URL | Required |
| `--count` | Number of requests | Required |
| `--start` | Starting number | 1 |
| `--payload` | Template file | payload.json |
| `--username` | NTLM username | $API_USER |
| `--password` | NTLM password | $API_PASSWORD |
| `--domain` | NTLM domain | DFIIKID |
| `--company` | Company header | Store 236 |
| `--delay` | Delay between requests (s) | 0 |
| `--retries` | Retry attempts | 3 |
| `--timeout` | Request timeout (s) | 30 |
| `--log-file` | Log output file | logs.jsonl |

## Exit Codes

- `0` - Success
- `2` - Input/argument error
- `3` - Authentication failure
- `4` - Fatal runtime error

## Files

- `runner.py` - Main script
- `payload.json` - JSON template (customize this!)
- `README.md` - Full documentation
- `logs.jsonl` - Output logs (created after run)
- `test_validation.ps1` - Windows test script
- `test_validation.sh` - Linux test script
