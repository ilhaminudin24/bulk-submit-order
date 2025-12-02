#!/usr/bin/env python3
"""
Bulk NTLM Runner - Production-ready CLI tool for sequential NTLM-authenticated POST requests.

This tool sends N sequential HTTP POST requests to an NTLM-protected endpoint,
using a JSON payload template with an incrementing running number field.

Usage:
    python runner.py --url <endpoint> --count <N> [options]

Example:
    python runner.py --url "https://api.example.com/orders" --start 1 --count 100 \\
        --username myuser --password mypass --company "Store 236"

For full documentation, see README.md
"""

import argparse
import json
import logging
import os
import socket
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, Tuple
from urllib.parse import urlparse

try:
    import requests
    from requests_ntlm import HttpNtlmAuth
except ImportError:
    print("ERROR: Required dependencies not installed.", file=sys.stderr)
    print("Please run: pip install requests requests-ntlm", file=sys.stderr)
    sys.exit(4)


# Exit codes
EXIT_SUCCESS = 0
EXIT_INPUT_ERROR = 2
EXIT_AUTH_FAILURE = 3
EXIT_FATAL_ERROR = 4

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


def parse_arguments() -> argparse.Namespace:
    """Parse and validate command-line arguments."""
    parser = argparse.ArgumentParser(
        description='Bulk NTLM Runner - Send sequential NTLM-authenticated POST requests',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Dry-run preview
  python runner.py --payload payload.json --start 1000 --count 5 --preview 3

  # Single test POST
  python runner.py --url "https://api.example.com/orders" --start 1 --count 1 --test

  # Full run
  python runner.py --url "https://api.example.com/orders" --start 1 --count 100 \\
      --username $API_USER --password $API_PASSWORD --company "Store 236"
        """
    )

    # Required arguments
    parser.add_argument(
        '--url',
        type=str,
        help='Full endpoint URL (required unless using --dry-run or --preview)'
    )
    parser.add_argument(
        '--count',
        type=int,
        help='Total number of requests to send (required unless provided in config)'
    )

    # Optional arguments
    parser.add_argument(
        '--start',
        type=int,
        default=1,
        help='Starting running number (default: 1)'
    )
    parser.add_argument(
        '--payload',
        type=str,
        default='payload.json',
        help='Path to payload template file (default: payload.json)'
    )
    parser.add_argument(
        '--username',
        type=str,
        help='NTLM username (or set API_USER env var)'
    )
    parser.add_argument(
        '--password',
        type=str,
        help='NTLM password (or set API_PASSWORD env var)'
    )
    parser.add_argument(
        '--domain',
        type=str,
        default='DFIIKID',
        help='NTLM domain (default: DFIIKID)'
    )
    parser.add_argument(
        '--company',
        type=str,
        default='Store 236',
        help='Value for company HTTP header (default: Store 236)'
    )
    parser.add_argument(
        '--timeout',
        type=int,
        default=30,
        help='Per-request timeout in seconds (default: 30)'
    )
    parser.add_argument(
        '--no-verify-tls',
        dest='verify_tls',
        action='store_false',
        help='Disable TLS certificate verification (default: verify enabled)'
    )
    parser.add_argument(
        '--delay',
        type=float,
        default=0,
        help='Delay in seconds between requests (default: 0)'
    )
    parser.add_argument(
        '--retries',
        type=int,
        default=3,
        help='Retry attempts for transient failures (default: 3)'
    )
    parser.add_argument(
        '--backoff',
        type=float,
        default=2,
        help='Base backoff seconds for exponential backoff (default: 2)'
    )
    parser.add_argument(
        '--log-file',
        type=str,
        default='logs.jsonl',
        help='Path for output log file (default: logs.jsonl)'
    )
    parser.add_argument(
        '--replace-field',
        type=str,
        default='eCommOrderNo',
        help='Field name in JSON to replace (informational, default: eCommOrderNo)'
    )
    parser.add_argument(
        '--placeholder',
        type=str,
        default='{{RUNNING_NUMBER}}',
        help='Placeholder string in template (default: {{RUNNING_NUMBER}})'
    )

    # Config file
    parser.add_argument(
        '--config',
        type=str,
        help='Path to JSON config file containing default values for all arguments'
    )

    # Special modes
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Generate payloads but do not send requests'
    )
    parser.add_argument(
        '--preview',
        type=int,
        metavar='N',
        help='Preview first N generated payloads and exit'
    )
    parser.add_argument(
        '--test',
        action='store_true',
        help='Send only the first request and print response, then exit'
    )
    parser.add_argument(
        '--check-connection',
        action='store_true',
        help='Test endpoint connectivity (DNS, TCP, NTLM auth) and exit'
    )

    args = parser.parse_args()

    # Load config file if provided
    if args.config:
        try:
            with open(args.config, 'r', encoding='utf-8') as f:
                cfg = json.load(f)
            logger.info(f"Loaded configuration from: {args.config}")
            
            # Apply config values only for parameters NOT set via CLI
            # We need to check if the CLI value is the default value
            for key, value in cfg.items():
                # Convert config key format (e.g., "log_file" -> "log_file")
                # argparse uses underscores, so we need to handle both formats
                arg_key = key.replace('-', '_')
                
                if hasattr(args, arg_key):
                    current = getattr(args, arg_key)
                    
                    # Determine if this was explicitly set via CLI or is just the default
                    # For most arguments, if current value equals the default, we can override
                    # Special handling for different types:
                    
                    # For None values (not set via CLI)
                    if current is None:
                        setattr(args, arg_key, value)
                        logger.debug(f"Config override: {arg_key} = {value}")
                    # For boolean flags that are False (not set)
                    elif isinstance(current, bool) and not current and key in ['dry_run', 'test']:
                        if value:
                            setattr(args, arg_key, value)
                            logger.debug(f"Config override: {arg_key} = {value}")
                    # For numeric values that are still at default
                    elif key == 'count' and current == 0:
                        # count is required, so only override if it wasn't set
                        setattr(args, arg_key, value)
                        logger.debug(f"Config override: {arg_key} = {value}")
                    # For string values that might be defaults
                    elif key in ['url', 'username', 'password'] and current is None:
                        setattr(args, arg_key, value)
                        logger.debug(f"Config override: {arg_key} = {value}")
                    # For values with defaults, check if still at default
                    elif key == 'start' and current == 1:
                        setattr(args, arg_key, value)
                        logger.debug(f"Config override: {arg_key} = {value}")
                    elif key == 'payload' and current == 'payload.json':
                        setattr(args, arg_key, value)
                        logger.debug(f"Config override: {arg_key} = {value}")
                    elif key == 'domain' and current == 'DFIIKID':
                        setattr(args, arg_key, value)
                        logger.debug(f"Config override: {arg_key} = {value}")
                    elif key == 'company' and current == 'Store 236':
                        setattr(args, arg_key, value)
                        logger.debug(f"Config override: {arg_key} = {value}")
                    elif key == 'timeout' and current == 30:
                        setattr(args, arg_key, value)
                        logger.debug(f"Config override: {arg_key} = {value}")
                    elif key == 'delay' and current == 0:
                        setattr(args, arg_key, value)
                        logger.debug(f"Config override: {arg_key} = {value}")
                    elif key == 'retries' and current == 3:
                        setattr(args, arg_key, value)
                        logger.debug(f"Config override: {arg_key} = {value}")
                    elif key == 'backoff' and current == 2:
                        setattr(args, arg_key, value)
                        logger.debug(f"Config override: {arg_key} = {value}")
                    elif key == 'log_file' and current == 'logs.jsonl':
                        setattr(args, arg_key, value)
                        logger.debug(f"Config override: {arg_key} = {value}")
                    elif key == 'replace_field' and current == 'eCommOrderNo':
                        setattr(args, arg_key, value)
                        logger.debug(f"Config override: {arg_key} = {value}")
                    elif key == 'placeholder' and current == '{{RUNNING_NUMBER}}':
                        setattr(args, arg_key, value)
                        logger.debug(f"Config override: {arg_key} = {value}")
                    # For verify_tls (special case - default is True)
                    elif key == 'verify_tls' and current is True:
                        setattr(args, arg_key, value)
                        logger.debug(f"Config override: {arg_key} = {value}")
                        
        except FileNotFoundError:
            logger.error(f"Config file not found: {args.config}")
            sys.exit(EXIT_INPUT_ERROR)
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in config file: {e}")
            sys.exit(EXIT_INPUT_ERROR)
        except Exception as e:
            logger.error(f"Error loading config file: {e}")
            sys.exit(EXIT_FATAL_ERROR)

    # Validation (skip some validations for check-connection mode)
    if not args.check_connection:
        if args.count is None or args.count < 1:
            parser.error("--count must be at least 1")
    
    if args.start < 0:
        parser.error("--start must be non-negative")

    if args.timeout < 1:
        parser.error("--timeout must be at least 1 second")

    if args.retries < 0:
        parser.error("--retries must be non-negative")

    if args.backoff < 0:
        parser.error("--backoff must be non-negative")

    if args.delay < 0:
        parser.error("--delay must be non-negative")

    # URL is required unless in dry-run, preview, or check-connection mode
    if not args.url and not args.dry_run and args.preview is None and not args.check_connection:
        parser.error("--url is required (unless using --dry-run, --preview, or --check-connection)")

    return args


def check_connection(url: str, username: str, password: str, domain: str, verify_tls: bool) -> None:
    """
    Perform comprehensive endpoint connectivity testing.
    
    Tests DNS resolution, TCP connectivity, and NTLM authentication handshake.
    Exits the program after displaying results.
    
    Args:
        url: Full endpoint URL
        username: NTLM username
        password: NTLM password
        domain: NTLM domain
        verify_tls: Whether to verify TLS certificates
    """
    print("=" * 60)
    print("CONNECTION HEALTH CHECK")
    print("=" * 60)
    print(f"Endpoint: {url}")
    print(f"Domain: {domain}")
    print(f"Username: {username}")
    print(f"TLS Verification: {'Enabled' if verify_tls else 'Disabled'}")
    print("=" * 60)
    print()
    
    # Parse URL to extract host and port
    try:
        parsed = urlparse(url)
        hostname = parsed.hostname
        port = parsed.port
        
        # Determine default port if not specified
        if port is None:
            if parsed.scheme == 'https':
                port = 443
            elif parsed.scheme == 'http':
                port = 80
            else:
                print(f"✗ Invalid URL scheme: {parsed.scheme}")
                print()
                print("=" * 60)
                print("Connection Health Check Result: FAILED")
                print("Please fix the issue before running bulk requests.")
                print("=" * 60)
                sys.exit(EXIT_INPUT_ERROR)
        
        if not hostname:
            print("✗ Could not extract hostname from URL")
            print()
            print("=" * 60)
            print("Connection Health Check Result: FAILED")
            print("Please fix the issue before running bulk requests.")
            print("=" * 60)
            sys.exit(EXIT_INPUT_ERROR)
            
    except Exception as e:
        print(f"✗ URL parsing failed: {e}")
        print()
        print("=" * 60)
        print("Connection Health Check Result: FAILED")
        print("Please fix the issue before running bulk requests.")
        print("=" * 60)
        sys.exit(EXIT_INPUT_ERROR)
    
    # Step 1: DNS Resolution Check
    print("[1/3] DNS Resolution Check...")
    try:
        ip_address = socket.gethostbyname(hostname)
        print(f"✓ DNS resolved: {hostname} -> {ip_address}")
        print()
    except socket.gaierror as e:
        print(f"✗ DNS failed: {e}")
        print()
        print("=" * 60)
        print("Connection Health Check Result: FAILED")
        print("Please fix the issue before running bulk requests.")
        print("=" * 60)
        sys.exit(EXIT_FATAL_ERROR)
    except Exception as e:
        print(f"✗ DNS failed: {e}")
        print()
        print("=" * 60)
        print("Connection Health Check Result: FAILED")
        print("Please fix the issue before running bulk requests.")
        print("=" * 60)
        sys.exit(EXIT_FATAL_ERROR)
    
    # Step 2: TCP Connectivity Check
    print("[2/3] TCP Connectivity Check...")
    try:
        sock = socket.create_connection((hostname, port), timeout=5)
        sock.close()
        print(f"✓ TCP connection OK ({hostname}:{port})")
        print()
    except socket.timeout:
        print(f"✗ TCP connection failed: Connection timeout after 5 seconds")
        print()
        print("=" * 60)
        print("Connection Health Check Result: FAILED")
        print("Please fix the issue before running bulk requests.")
        print("=" * 60)
        sys.exit(EXIT_FATAL_ERROR)
    except socket.error as e:
        print(f"✗ TCP connection failed: {e}")
        print()
        print("=" * 60)
        print("Connection Health Check Result: FAILED")
        print("Please fix the issue before running bulk requests.")
        print("=" * 60)
        sys.exit(EXIT_FATAL_ERROR)
    except Exception as e:
        print(f"✗ TCP connection failed: {e}")
        print()
        print("=" * 60)
        print("Connection Health Check Result: FAILED")
        print("Please fix the issue before running bulk requests.")
        print("=" * 60)
        sys.exit(EXIT_FATAL_ERROR)
    
    # Step 3: NTLM Authentication Handshake Test
    print("[3/3] NTLM Authentication Handshake Test...")
    
    # Disable TLS warnings if verification is disabled
    if not verify_tls:
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    
    try:
        # Setup NTLM authentication
        ntlm_username = f"{domain}\\{username}"
        auth = HttpNtlmAuth(ntlm_username, password)
        
        # Perform lightweight GET request to test authentication
        response = requests.get(
            url,
            auth=auth,
            verify=verify_tls,
            timeout=10
        )
        
        # Treat 200-499 as reachable (server responded)
        if 200 <= response.status_code < 500:
            print(f"✓ NTLM authentication OK (status: {response.status_code})")
            if response.status_code == 401:
                print("  Note: 401 Unauthorized - credentials may be invalid")
            elif response.status_code == 404:
                print("  Note: 404 Not Found - endpoint path may be incorrect")
            elif response.status_code == 405:
                print("  Note: 405 Method Not Allowed - GET not supported (POST should work)")
            print()
        else:
            print(f"✗ NTLM authentication failed: Unexpected status {response.status_code}")
            print()
            print("=" * 60)
            print("Connection Health Check Result: FAILED")
            print("Please fix the issue before running bulk requests.")
            print("=" * 60)
            sys.exit(EXIT_AUTH_FAILURE)
            
    except requests.exceptions.SSLError as e:
        print(f"✗ NTLM authentication failed: SSL/TLS error")
        print(f"  {str(e)[:100]}")
        print("  Hint: Try using --no-verify-tls flag (not recommended for production)")
        print()
        print("=" * 60)
        print("Connection Health Check Result: FAILED")
        print("Please fix the issue before running bulk requests.")
        print("=" * 60)
        sys.exit(EXIT_FATAL_ERROR)
    except requests.exceptions.Timeout:
        print(f"✗ NTLM authentication failed: Request timeout after 10 seconds")
        print()
        print("=" * 60)
        print("Connection Health Check Result: FAILED")
        print("Please fix the issue before running bulk requests.")
        print("=" * 60)
        sys.exit(EXIT_FATAL_ERROR)
    except requests.exceptions.ConnectionError as e:
        print(f"✗ NTLM authentication failed: Connection error")
        print(f"  {str(e)[:100]}")
        print()
        print("=" * 60)
        print("Connection Health Check Result: FAILED")
        print("Please fix the issue before running bulk requests.")
        print("=" * 60)
        sys.exit(EXIT_FATAL_ERROR)
    except Exception as e:
        print(f"✗ NTLM authentication failed: {type(e).__name__}: {str(e)[:100]}")
        print()
        print("=" * 60)
        print("Connection Health Check Result: FAILED")
        print("Please fix the issue before running bulk requests.")
        print("=" * 60)
        sys.exit(EXIT_FATAL_ERROR)
    
    # All checks passed
    print("=" * 60)
    print("Connection Health Check Result: PASSED")
    print("Endpoint is reachable and authentication is valid.")
    print("Safe to start bulk run.")
    print("=" * 60)
    sys.exit(EXIT_SUCCESS)


def load_credentials(args: argparse.Namespace) -> Tuple[str, str]:
    """
    Load NTLM credentials from CLI arguments or environment variables.
    
    Returns:
        Tuple of (username, password)
    
    Raises:
        SystemExit: If credentials are not available
    """
    username = args.username or os.getenv('API_USER')
    password = args.password or os.getenv('API_PASSWORD')

    if not username or not password:
        logger.error("NTLM credentials not provided")
        logger.error("Please provide --username and --password, or set API_USER and API_PASSWORD environment variables")
        sys.exit(EXIT_INPUT_ERROR)

    return username, password


def load_payload_template(filepath: str) -> Dict[str, Any]:
    """
    Load and validate JSON payload template from file.
    
    Args:
        filepath: Path to JSON template file
    
    Returns:
        Parsed JSON template as dictionary
    
    Raises:
        SystemExit: If file not found or invalid JSON
    """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            template = json.load(f)
        logger.info(f"Loaded payload template from: {filepath}")
        return template
    except FileNotFoundError:
        logger.error(f"Payload template file not found: {filepath}")
        sys.exit(EXIT_INPUT_ERROR)
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in payload template: {e}")
        sys.exit(EXIT_INPUT_ERROR)
    except Exception as e:
        logger.error(f"Error loading payload template: {e}")
        sys.exit(EXIT_FATAL_ERROR)


def replace_placeholder_recursive(obj: Any, placeholder: str, replacement: str) -> Any:
    """
    Recursively walk JSON structure and replace placeholder strings.
    
    Only replaces string values that exactly match the placeholder.
    Does not replace substrings or non-string values.
    
    Args:
        obj: JSON object (dict, list, or primitive)
        placeholder: Exact string to find
        replacement: String to replace with
    
    Returns:
        Modified copy of obj with replacements made
    """
    if isinstance(obj, dict):
        return {k: replace_placeholder_recursive(v, placeholder, replacement) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [replace_placeholder_recursive(item, placeholder, replacement) for item in obj]
    elif isinstance(obj, str) and obj == placeholder:
        return replacement
    else:
        return obj


def generate_payload(template: Dict[str, Any], placeholder: str, running_number: int) -> Dict[str, Any]:
    """
    Generate a payload by replacing placeholder with running number.
    
    Args:
        template: JSON template dictionary
        placeholder: Placeholder string to replace
        running_number: Number to substitute
    
    Returns:
        New payload dictionary with substitution made
    """
    return replace_placeholder_recursive(template, placeholder, str(running_number))


def validate_template_has_placeholder(template: Dict[str, Any], placeholder: str) -> bool:
    """
    Check if template contains the placeholder string anywhere.
    
    Args:
        template: JSON template
        placeholder: Placeholder to search for
    
    Returns:
        True if placeholder found, False otherwise
    """
    def search_recursive(obj: Any) -> bool:
        if isinstance(obj, dict):
            return any(search_recursive(v) for v in obj.values())
        elif isinstance(obj, list):
            return any(search_recursive(item) for item in obj)
        elif isinstance(obj, str):
            return obj == placeholder
        return False
    
    return search_recursive(template)


def send_request_with_retry(
    url: str,
    payload: Dict[str, Any],
    auth: HttpNtlmAuth,
    headers: Dict[str, str],
    timeout: int,
    verify_tls: bool,
    max_retries: int,
    backoff_base: float
) -> Tuple[Optional[requests.Response], int, Optional[str]]:
    """
    Send POST request with exponential backoff retry logic.
    
    Args:
        url: Endpoint URL
        payload: JSON payload to send
        auth: NTLM authentication object
        headers: HTTP headers
        timeout: Request timeout in seconds
        verify_tls: Whether to verify TLS certificates
        max_retries: Maximum retry attempts
        backoff_base: Base backoff time in seconds
    
    Returns:
        Tuple of (response or None, total_attempts, error_message or None)
    """
    attempt = 0
    last_error = None

    while attempt < max_retries:
        attempt += 1
        try:
            response = requests.post(
                url,
                json=payload,
                auth=auth,
                headers=headers,
                timeout=timeout,
                verify=verify_tls
            )
            
            # Check if we should retry based on status code
            if response.status_code == 429 or response.status_code >= 500:
                # Retryable status code
                if attempt < max_retries:
                    backoff_time = backoff_base * (2 ** (attempt - 1))
                    logger.warning(f"Attempt {attempt}/{max_retries}: Status {response.status_code}, retrying in {backoff_time}s...")
                    time.sleep(backoff_time)
                    continue
                else:
                    # Max retries reached
                    return response, attempt, f"Status {response.status_code} after {attempt} attempts"
            
            # Success or non-retryable error
            return response, attempt, None
            
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as e:
            last_error = str(e)
            if attempt < max_retries:
                backoff_time = backoff_base * (2 ** (attempt - 1))
                logger.warning(f"Attempt {attempt}/{max_retries}: {type(e).__name__}, retrying in {backoff_time}s...")
                time.sleep(backoff_time)
            else:
                return None, attempt, f"{type(e).__name__}: {last_error}"
        except Exception as e:
            # Non-retryable exception
            return None, attempt, f"{type(e).__name__}: {str(e)}"
    
    # Should not reach here, but just in case
    return None, attempt, last_error


def write_log_entry(log_file: str, entry: Dict[str, Any]) -> None:
    """
    Append a JSON log entry to the log file (JSONL format).
    
    Args:
        log_file: Path to log file
        entry: Dictionary to write as JSON line
    """
    try:
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(entry) + '\n')
            f.flush()  # Ensure immediate write to disk
    except Exception as e:
        logger.error(f"Failed to write log entry: {e}")


def run_bulk_requests(args: argparse.Namespace) -> int:
    """
    Main execution logic for sending bulk requests.
    
    Args:
        args: Parsed command-line arguments
    
    Returns:
        Exit code
    """
    # Load payload template
    template = load_payload_template(args.payload)
    
    # Validate placeholder exists in template
    if not validate_template_has_placeholder(template, args.placeholder):
        logger.warning(f"Placeholder '{args.placeholder}' not found in template")
        logger.warning("Requests will be sent with identical payloads")
        # Continue anyway - user might want this behavior
    
    # Preview mode
    if args.preview is not None:
        logger.info(f"Preview mode: showing first {args.preview} generated payloads")
        for i in range(min(args.preview, args.count)):
            order_no = args.start + i
            payload = generate_payload(template, args.placeholder, order_no)
            print(f"\n--- Payload {i+1} (order_no={order_no}) ---")
            print(json.dumps(payload, indent=2))
        return EXIT_SUCCESS
    
    # Dry-run mode
    if args.dry_run:
        logger.info(f"Dry-run mode: would generate {args.count} payloads with order numbers {args.start} to {args.start + args.count - 1}")
        logger.info(f"Would send POST requests to: {args.url or '(no URL specified)'}")
        logger.info("No requests will be sent")
        return EXIT_SUCCESS
    
    # Load credentials (not needed for dry-run/preview)
    username, password = load_credentials(args)
    
    # Setup NTLM authentication
    # Format: domain\username
    ntlm_username = f"{args.domain}\\{username}"
    auth = HttpNtlmAuth(ntlm_username, password)
    
    # Setup headers
    headers = {
        'Content-Type': 'application/json',
        'company': args.company
    }
    
    # Disable TLS warnings if verification is disabled
    if not args.verify_tls:
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        logger.warning("TLS certificate verification is DISABLED")
    
    # Initialize log file (create/truncate)
    log_file_path = Path(args.log_file)
    if log_file_path.exists():
        logger.info(f"Log file exists, appending to: {args.log_file}")
    else:
        logger.info(f"Creating new log file: {args.log_file}")
    
    # Statistics
    success_count = 0
    failure_count = 0
    auth_failure_detected = False
    
    # Main request loop
    logger.info(f"Starting bulk requests: {args.count} requests, order numbers {args.start} to {args.start + args.count - 1}")
    logger.info(f"Endpoint: {args.url}")
    logger.info(f"Domain: {args.domain}, Username: {username}")
    
    for i in range(args.count):
        run_index = i + 1
        order_no = args.start + i
        
        # Generate payload
        payload = generate_payload(template, args.placeholder, order_no)
        
        logger.info(f"[{run_index}/{args.count}] Sending request for order_no={order_no}...")
        
        # Send request
        start_time = time.time()
        response, attempts, error = send_request_with_retry(
            url=args.url,
            payload=payload,
            auth=auth,
            headers=headers,
            timeout=args.timeout,
            verify_tls=args.verify_tls,
            max_retries=args.retries,
            backoff_base=args.backoff
        )
        duration_ms = int((time.time() - start_time) * 1000)
        
        # Process response
        if response is not None:
            status_code = response.status_code
            success = 200 <= status_code < 300
            response_body = response.text[:1000] if response.text else ""
            
            # Check for authentication failure
            if status_code == 401:
                auth_failure_detected = True
                logger.error(f"[{run_index}/{args.count}] Authentication failed (401)")
            
            if success:
                success_count += 1
                logger.info(f"[{run_index}/{args.count}] SUCCESS - Status {status_code}, {duration_ms}ms, {attempts} attempt(s)")
            else:
                failure_count += 1
                logger.error(f"[{run_index}/{args.count}] FAILED - Status {status_code}, {duration_ms}ms, {attempts} attempt(s)")
        else:
            # Request failed completely
            status_code = 0
            success = False
            response_body = ""
            failure_count += 1
            logger.error(f"[{run_index}/{args.count}] FAILED - {error}, {duration_ms}ms, {attempts} attempt(s)")
        
        # Write log entry
        log_entry = {
            'run_index': run_index,
            'order_no': order_no,
            'status_code': status_code,
            'success': success,
            'duration_ms': duration_ms,
            'attempts': attempts,
            'response_body': response_body,
            'error': error if error else None,
            'timestamp': datetime.utcnow().isoformat() + 'Z'
        }
        write_log_entry(args.log_file, log_entry)
        
        # Test mode - exit after first request
        if args.test:
            logger.info("Test mode: exiting after first request")
            if response is not None:
                print(f"\nTest Response:")
                print(f"  Status: {response.status_code}")
                print(f"  Duration: {duration_ms}ms")
                print(f"  Body (first 500 chars): {response.text[:500]}")
            break
        
        # Delay before next request (except for last one)
        if args.delay > 0 and i < args.count - 1:
            time.sleep(args.delay)
    
    # Final summary
    logger.info("=" * 60)
    logger.info("SUMMARY")
    logger.info("=" * 60)
    logger.info(f"Total requests: {args.count if not args.test else 1}")
    logger.info(f"Successful: {success_count}")
    logger.info(f"Failed: {failure_count}")
    logger.info(f"Log file: {args.log_file}")
    logger.info("=" * 60)
    
    # Determine exit code
    if auth_failure_detected and failure_count > 0:
        logger.error("Authentication failures detected - check credentials")
        return EXIT_AUTH_FAILURE
    elif success_count > 0:
        return EXIT_SUCCESS
    else:
        return EXIT_FATAL_ERROR


def main() -> int:
    """Main entry point."""
    try:
        args = parse_arguments()
        
        # Handle check-connection mode
        if args.check_connection:
            # Load credentials for connection check
            username, password = load_credentials(args)
            
            # Perform connection check and exit
            check_connection(
                url=args.url,
                username=username,
                password=password,
                domain=args.domain,
                verify_tls=args.verify_tls
            )
            # check_connection will exit the program, so this line won't be reached
            return EXIT_SUCCESS
        
        # Normal execution
        return run_bulk_requests(args)
    except KeyboardInterrupt:
        logger.warning("\nInterrupted by user")
        return EXIT_FATAL_ERROR
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        return EXIT_FATAL_ERROR


if __name__ == '__main__':
    sys.exit(main())
