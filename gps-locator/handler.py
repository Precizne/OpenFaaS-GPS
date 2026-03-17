"""
GPS Location Microservice — OpenFaaS Function Handler
=====================================================
Returns GPS coordinates and location metadata for a given IP address
using the ip-api.com free geolocation API.

Supports:
  - GET:  auto-detects caller IP from X-Forwarded-For header
  - POST: accepts JSON body with {"ip": "x.x.x.x"} for explicit lookup

Author: 2022BCS0168
Course: CSS421 — Edge Computing
"""

import json
import requests
from datetime import datetime, timezone


# ip-api.com endpoint — free tier, no API key required
# Rate limit: 45 requests/minute (sufficient for demo)
GEOLOCATION_API = "http://ip-api.com/json/{ip}"

# Fields to request from ip-api.com
API_FIELDS = (
    "status,message,continent,country,countryCode,region,regionName,"
    "city,zip,lat,lon,timezone,offset,isp,org,as,query"
)

# Fallback coordinates — IIIT Kottayam campus
FALLBACK_LOCATION = {
    "latitude": 9.5741,
    "longitude": 76.5370,
    "city": "Kottayam",
    "region": "Kerala",
    "country": "India",
    "country_code": "IN",
    "timezone": "Asia/Kolkata",
}


def _extract_client_ip(event):
    """
    Extract the client IP address from the request.
    Priority: X-Forwarded-For header > X-Real-Ip > POST body > fallback
    """
    headers = event.headers or {}

    # Check X-Forwarded-For (standard proxy header)
    forwarded_for = headers.get("X-Forwarded-For", headers.get("x-forwarded-for", ""))
    if forwarded_for:
        # Take the first IP in the chain (original client)
        return forwarded_for.split(",")[0].strip()

    # Check X-Real-Ip
    real_ip = headers.get("X-Real-Ip", headers.get("x-real-ip", ""))
    if real_ip:
        return real_ip.strip()

    # Check POST body for explicit IP
    if event.body:
        try:
            body_str = event.body.decode("utf-8") if isinstance(event.body, bytes) else event.body
            body = json.loads(body_str)
            if isinstance(body, dict) and body.get("ip"):
                return body["ip"].strip()
        except (json.JSONDecodeError, AttributeError, UnicodeDecodeError):
            # Body might be plain text IP
            candidate = body_str.strip() if 'body_str' in dir() else str(event.body).strip()
            if _is_valid_ip(candidate):
                return candidate

    return None


def _is_valid_ip(ip_str):
    """Basic validation for IPv4 address format."""
    parts = ip_str.split(".")
    if len(parts) != 4:
        return False
    try:
        return all(0 <= int(p) <= 255 for p in parts)
    except ValueError:
        return False


def _fetch_geolocation(ip_address):
    """
    Call ip-api.com to resolve an IP address to GPS coordinates.
    Returns a dict with location data or raises an exception.
    """
    url = GEOLOCATION_API.format(ip=ip_address)
    response = requests.get(
        url,
        params={"fields": API_FIELDS},
        timeout=10,
    )
    response.raise_for_status()
    data = response.json()

    if data.get("status") != "success":
        raise ValueError(
            f"Geolocation lookup failed: {data.get('message', 'Unknown error')}"
        )

    return data


def _build_response(geo_data, client_ip):
    """
    Build structed JSON response from raw geolocation API data.
    """
    lat = geo_data.get("lat", FALLBACK_LOCATION["latitude"])
    lon = geo_data.get("lon", FALLBACK_LOCATION["longitude"])

    return {
        "status": "success",
        "ip_address": client_ip,
        "location": {
            "latitude": lat,
            "longitude": lon,
            "city": geo_data.get("city", "Unknown"),
            "region": geo_data.get("regionName", "Unknown"),
            "country": geo_data.get("country", "Unknown"),
            "country_code": geo_data.get("countryCode", ""),
            "continent": geo_data.get("continent", ""),
            "zip_code": geo_data.get("zip", ""),
            "timezone": geo_data.get("timezone", "UTC"),
            "utc_offset": geo_data.get("offset", 0),
        },
        "network": {
            "isp": geo_data.get("isp", "Unknown"),
            "organization": geo_data.get("org", "Unknown"),
            "as_number": geo_data.get("as", ""),
        },
        "maps_url": f"https://www.google.com/maps?q={lat},{lon}",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": {
            "name": "gps-locator",
            "version": "1.0.0",
            "platform": "OpenFaaS",
            "description": "GPS Location Sharing Microservice",
        },
    }


def _error_response(message, status_code=500):
    """Build an error response."""
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(
            {
                "status": "error",
                "message": message,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
            indent=2,
        ),
    }


def handle(event, context):
    """
    Main handler — entry point for the OpenFaaS function.

    Routes:
      GET  /function/gps-locator          → auto-detect IP, return location
      POST /function/gps-locator          → lookup IP from body
      GET  /function/gps-locator?ip=x.x.x → lookup specific IP

    Returns:
      JSON with GPS coordinates, city/country, ISP, and Google Maps link.
    """
    try:
        # Extract IP from query params, headers, or body
        query = event.query or {}
        client_ip = query.get("ip") or _extract_client_ip(event)

        # If no IP could be detected, use a well-known public IP for demo
        if not client_ip or client_ip in ("127.0.0.1", "::1", "localhost"):
            # Use fallback — demonstrate with a known Indian IP
            # In production, the gateway would provide the real client IP
            client_ip = "49.37.153.10"  # Sample Indian IP for demonstration

        # Fetch geolocation data
        geo_data = _fetch_geolocation(client_ip)

        # Build response
        result = _build_response(geo_data, client_ip)

        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
                "Access-Control-Allow-Headers": "Content-Type",
                "X-Function-Name": "gps-locator",
                "X-Function-Version": "1.0.0",
            },
            "body": json.dumps(result, indent=2),
        }

    except requests.exceptions.Timeout:
        return _error_response("Geolocation API timeout — try again later", 504)

    except requests.exceptions.ConnectionError:
        return _error_response("Cannot reach geolocation service", 502)

    except ValueError as e:
        return _error_response(str(e), 422)

    except Exception as e:
        return _error_response(f"Internal server error: {str(e)}", 500)
