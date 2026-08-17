import json
import urllib.error
import urllib.parse
import urllib.request

from voice_agent.config import WHITELABEL_AGENT_CONFIG_URL


def fetch_json(url: str, method="GET", payload=None, headers=None):
    request_headers = {"Accept": "application/json", **(headers or {})}
    data = None

    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        request_headers["Content-Type"] = "application/json"

    request = urllib.request.Request(url, data=data, headers=request_headers, method=method)

    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            body = response.read().decode("utf-8")
            return json.loads(body) if body else None
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        try:
            error_payload = json.loads(body)
            message = error_payload.get("error") or error_payload.get("message") or body
        except json.JSONDecodeError:
            message = body or str(error)
        raise RuntimeError(message)


def fetch_whitelabel_agent_config():
    if not WHITELABEL_AGENT_CONFIG_URL:
        return None

    return fetch_json(WHITELABEL_AGENT_CONFIG_URL)


def append_query_params(url: str, params: dict) -> str:
    parsed = urllib.parse.urlparse(url)
    query = dict(urllib.parse.parse_qsl(parsed.query))
    query.update({key: str(value) for key, value in params.items() if value is not None})
    return urllib.parse.urlunparse(parsed._replace(query=urllib.parse.urlencode(query)))


def response_slots(payload):
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        slots = payload.get("slots")
        if isinstance(slots, list):
            return slots
    return []


def response_reservation_code(payload):
    if not isinstance(payload, dict):
        return None

    reservation = payload.get("reservation")
    if isinstance(reservation, dict) and reservation.get("reservation_code"):
        return reservation["reservation_code"]
    return payload.get("reservation_code") or payload.get("code") or payload.get("id")
