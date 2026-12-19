import geoip2.database
from django.conf import settings
from user_agents import parse

# Keep one reader open, don't open file on every login
_reader = None

def get_geo_reader():
    global _reader

    if _reader is None:
        _reader = geoip2.database.Reader(str(settings.GEOIP_CITY))
    return _reader


def parse_user_agent(user_agent_string: str):
    ua = parse(user_agent_string or "")

    return {
        "device_name": f"{ua.device.brand or ''} {ua.device.model or ''}".strip() or "Unknown Device",
        "device_type": "mobile" if ua.is_mobile else "tablet" if ua.is_tablet else "pc" if ua.is_pc else "bot" if ua.is_bot else "other",
        "browser": f"{ua.browser.family} {ua.browser.version_string}",
        "os": f"{ua.os.family} {ua.os.version_string}",
    }

def get_client_ip(request):
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def geo_lookup(ip: str):
    if not ip or ip in ("127.0.0.1", "::1") or ip.startswith(("10.", "192.168.", "172.16.", "172.17.", "172.18.", "172.19.", "172.2", "172.30.", "172.31.")):
        return {"country": None, "city": None, "location": "Local / Private Network"}

    try:
        response = get_geo_reader().city(ip)
        city = response.city.name
        country = response.country.name
        return {
            "country": country,
            "city": city,
            "location": f"{city}, {country}" if city else country,
        }
    except Exception:
        # IP not in DB, or file missing, or invalid IP
        return {"country": None, "city": None, "location": "Unknown"}