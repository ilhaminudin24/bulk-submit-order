# Connection Check Feature - Documentation

## Overview

The `--check-connection` flag performs comprehensive endpoint connectivity testing without sending actual bulk requests. This is useful for validating your configuration before running a large batch of requests.

## Usage

```bash
python runner.py --check-connection [options]
```

### With Config File
```bash
python runner.py --config config.json --check-connection
```

### With CLI Arguments
```bash
python runner.py --url "https://api.example.com/orders" \
  --username myuser --password mypass \
  --domain DFIIKID --check-connection
```

## What It Tests

The connection check performs three sequential tests:

### 1. DNS Resolution Check
- Resolves the hostname to an IP address
- Uses `socket.gethostbyname()`
- **Pass**: Shows resolved IP address
- **Fail**: Exits immediately with error

### 2. TCP Connectivity Check
- Attempts to establish TCP connection to the host:port
- Timeout: 5 seconds
- **Pass**: Confirms TCP connection successful
- **Fail**: Exits immediately with error

### 3. NTLM Authentication Handshake Test
- Sends a lightweight HTTP GET request with NTLM authentication
- Timeout: 10 seconds
- Does NOT send payload data
- **Pass**: Status codes 200-499 (server responded)
- **Fail**: 5xx errors, timeouts, or connection errors

## Output Format

### Successful Check
```
============================================================
CONNECTION HEALTH CHECK
============================================================
Endpoint: https://api.example.com/orders
Domain: DFIIKID
Username: myuser
TLS Verification: Enabled
============================================================

[1/3] DNS Resolution Check...
✓ DNS resolved: api.example.com -> 192.168.1.100

[2/3] TCP Connectivity Check...
✓ TCP connection OK (api.example.com:443)

[3/3] NTLM Authentication Handshake Test...
✓ NTLM authentication OK (status: 405)
  Note: 405 Method Not Allowed - GET not supported (POST should work)

============================================================
Connection Health Check Result: PASSED
Endpoint is reachable and authentication is valid.
Safe to start bulk run.
============================================================
```

### Failed Check (DNS)
```
============================================================
CONNECTION HEALTH CHECK
============================================================
Endpoint: https://invalid-host.example.com/api
Domain: DFIIKID
Username: myuser
TLS Verification: Enabled
============================================================

[1/3] DNS Resolution Check...
✗ DNS failed: [Errno 11001] getaddrinfo failed

============================================================
Connection Health Check Result: FAILED
Please fix the issue before running bulk requests.
============================================================
```

## Exit Codes

| Code | Meaning |
|------|---------|
| 0 | All checks passed |
| 2 | Input error (invalid URL format) |
| 3 | Authentication failure (401 errors) |
| 4 | Connection failure (DNS, TCP, or network error) |

## Common Status Codes

When testing NTLM authentication, you may see:

| Status | Meaning | Action |
|--------|---------|--------|
| 200-299 | Success | ✅ Ready to run |
| 401 | Unauthorized | ❌ Check credentials |
| 404 | Not Found | ⚠️ Check endpoint URL path |
| 405 | Method Not Allowed | ✅ GET not allowed, but POST should work |
| 5xx | Server Error | ❌ Server issue, try again later |

## Use Cases

### 1. Before Running Bulk Requests
```bash
# Test connectivity first
python runner.py --config config.json --check-connection

# If passed, run bulk requests
python runner.py --config config.json
```

### 2. Troubleshooting Connection Issues
```bash
# Test with TLS verification disabled
python runner.py --config config.json --check-connection --no-verify-tls
```

### 3. Validating New Credentials
```bash
python runner.py --url "https://api.example.com" \
  --username newuser --password newpass \
  --check-connection
```

### 4. Testing Different Environments
```bash
# Test dev environment
python runner.py --config config.dev.json --check-connection

# Test staging environment
python runner.py --config config.staging.json --check-connection

# Test production environment
python runner.py --config config.prod.json --check-connection
```

## Behavior

### What It Does
- ✅ Tests DNS resolution
- ✅ Tests TCP connectivity
- ✅ Tests NTLM authentication
- ✅ Prints detailed results to console
- ✅ Exits immediately after check

### What It Does NOT Do
- ❌ Load payload template
- ❌ Generate payloads
- ❌ Send POST requests
- ❌ Write to log file
- ❌ Execute retry logic
- ❌ Run bulk request loop

## Troubleshooting

### DNS Resolution Failed
```
✗ DNS failed: [Errno 11001] getaddrinfo failed
```
**Solution**: Check hostname spelling, verify network connectivity, check DNS settings

### TCP Connection Failed
```
✗ TCP connection failed: Connection timeout after 5 seconds
```
**Solution**: Check firewall rules, verify port is correct, check if server is running

### SSL/TLS Error
```
✗ NTLM authentication failed: SSL/TLS error
  Hint: Try using --no-verify-tls flag
```
**Solution**: Install proper certificates OR use `--no-verify-tls` for testing (not recommended for production)

### Authentication Failed (401)
```
✓ NTLM authentication OK (status: 401)
  Note: 401 Unauthorized - credentials may be invalid
```
**Solution**: Verify username, password, and domain are correct

## Integration with Config File

The `--check-connection` flag works seamlessly with config files:

```json
{
    "url": "https://api.example.com/orders",
    "username": "myuser",
    "password": "mypass",
    "domain": "DFIIKID",
    "verify_tls": false
}
```

```bash
python runner.py --config config.json --check-connection
```

All settings from the config file are used for the connection check.

## Best Practices

1. **Always test before bulk runs**: Use `--check-connection` before sending hundreds of requests
2. **Test after config changes**: Verify connectivity when switching environments
3. **Validate credentials**: Test new credentials before using them in production
4. **Check TLS settings**: Ensure TLS verification works before running bulk requests
5. **Monitor exit codes**: Use exit codes in scripts to automate validation

## Example Workflow

```bash
# Step 1: Test connectivity
python runner.py --config config.json --check-connection

# Step 2: If passed, preview payloads
python runner.py --config config.json --preview 3

# Step 3: If satisfied, run bulk requests
python runner.py --config config.json
```
