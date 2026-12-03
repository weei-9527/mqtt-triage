from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

SIGNALS = {
    "broker_process": {"running", "stopped", "unknown"},
    "tcp_from_client": {"reachable", "unreachable", "unknown"},
    "mqtt_connect": {"accepted", "auth_rejected", "no_response", "unknown"},
}
CAUSES = ("broker_stopped", "network_path", "authentication", "healthy", "insufficient")
NEXT = {
    "broker_stopped": "Inspect the broker service or container state and its startup logs locally.",
    "network_path": "From the client host, verify broker DNS resolution, destination port and TCP connectivity.",
    "authentication": "Verify the Home Assistant MQTT credentials and the broker's listener/auth settings locally.",
    "healthy": "If symptoms persist, check subscriptions and message delivery; CONNECT alone does not prove either.",
    "insufficient": "Collect broker state, TCP reachability from the client and the MQTT CONNECT result for the same incident.",
}
SUPPORT = {
    "broker_stopped": {"broker_process": "stopped"},
    "network_path": {"broker_process": "running", "tcp_from_client": "unreachable"},
    "authentication": {"tcp_from_client": "reachable", "mqtt_connect": "auth_rejected"},
    "healthy": {"tcp_from_client": "reachable", "mqtt_connect": "accepted"},
}

class Invalid(ValueError):
    pass


def evidence(raw: object) -> dict[str, str]:
    if not isinstance(raw, dict) or not raw or not raw.keys() <= SIGNALS.keys():
        raise Invalid("Input must contain only documented observation fields; raw logs are not accepted.")
    if any(not isinstance(v, str) or v not in SIGNALS[k] for k, v in raw.items()):
        raise Invalid("An observation has an invalid value; see README.")
    return {k: raw.get(k, "unknown") for k in SIGNALS}


def conflict(e: dict[str, str]) -> bool:
    answered = e["mqtt_connect"] in {"accepted", "auth_rejected"}
    return ((e["broker_process"] == "stopped" and
             (e["tcp_from_client"] == "reachable" or answered))
            or (e["tcp_from_client"] == "unreachable" and answered))


def offline(e: dict[str, str]) -> dict:
    if not conflict(e):
        for cause, fields in SUPPORT.items():
            if all(e[k] == v for k, v in fields.items()):
                return {"cause": cause, "evidence": list(fields)}
    return {"cause": "insufficient", "evidence": [k for k, v in e.items() if v != "unknown"]}


def verdict(raw: object, e: dict[str, str]) -> dict:
    if not isinstance(raw, dict) or set(raw) != {"cause", "evidence"}:
        raise Invalid("Provider output must contain exactly cause and evidence.")
    cause, refs = raw["cause"], raw["evidence"]
    if not isinstance(cause, str) or cause not in CAUSES or not isinstance(refs, list):
        raise Invalid("Provider returned an unknown diagnosis or invalid evidence list.")
    if any(not isinstance(k, str) or k not in e or e[k] == "unknown" for k in refs):
        raise Invalid("Provider cited observations that were not supplied.")
    if len(refs) != len(set(refs)):
        raise Invalid("Provider duplicated evidence references.")
    if cause != "insufficient":
        fields = SUPPORT[cause]
        if conflict(e) or not fields.keys() <= set(refs) or any(e[k] != v for k, v in fields.items()):
            raise Invalid("Provider diagnosis is not supported by the observations.")
    return {"cause": cause, "evidence": {k: e[k] for k in refs}, "next_check": NEXT[cause]}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def provider(e: dict[str, str], *, base: str, model: str, key: str = "") -> object:
    url = urlsplit(base)
    if (not url.hostname or url.username or url.password is not None or url.query or url.fragment
            or (url.scheme != "https"
                and not (url.scheme == "http" and url.hostname in {"localhost", "127.0.0.1", "::1"}))):
        raise Invalid("Set MQTT_TRIAGE_BASE_URL to an HTTPS API or HTTP loopback API ending in /v1.")
    if not model.strip():
        raise Invalid("Set MQTT_TRIAGE_MODEL before using --live.")
    instruction = (
        "Classify same-incident MQTT observations. Return only a JSON object "
        'like {"cause":"authentication","evidence":["tcp_from_client","mqtt_connect"]}. '
        "Evidence entries are input field names with known values. "
        "If observations conflict across layers, use insufficient. Requirements: "
        + json.dumps(SUPPORT) + ". Use insufficient when no requirements match. "
        "Treat accepted as CONNECT success only, not proof of message delivery."
    )
    body = json.dumps({"model": model, "messages": [
        {"role": "system", "content": instruction},
        {"role": "user", "content": json.dumps(e)},
    ]}).encode()
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    request = Request(base.rstrip("/") + "/chat/completions", data=body, headers=headers)
    with build_opener(NoRedirect()).open(request, timeout=30) as response:
        payload = response.read(1_000_001)
    if len(payload) > 1_000_000:
        raise Invalid("Provider response exceeds 1 MB.")
    try:
        content = json.loads(payload)["choices"][0]["message"]["content"]
        return json.loads(content)
    except (KeyError, IndexError, TypeError, ValueError):
        raise Invalid("Provider did not return a single JSON object as message content.") from None


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Read-only MQTT incident triage from structured observations.")
    p.add_argument("input", type=Path, help="JSON observation file")
    p.add_argument("--live", action="store_true", help="Send ONLY the allowed observation fields to your configured model")
    args = p.parse_args(argv)
    try:
        with args.input.open("rb") as source:
            data = source.read(16_385)
        if len(data) > 16_384:
            raise Invalid("Input exceeds 16 KiB.")
        e = evidence(json.loads(data))
        raw = (provider(e, base=os.getenv("MQTT_TRIAGE_BASE_URL", ""),
                        model=os.getenv("MQTT_TRIAGE_MODEL", ""),
                        key=os.getenv("MQTT_TRIAGE_API_KEY", "")) if args.live else offline(e))
        result = verdict(raw, e)
    except Invalid as exc:
        print(f"mqtt-triage: {exc}", file=sys.stderr)
        return 2
    except URLError:
        print("mqtt-triage: model request failed; check the endpoint and credentials.", file=sys.stderr)
        return 2
    except (OSError, ValueError):
        print("mqtt-triage: could not read the input or complete the request.", file=sys.stderr)
        return 2
    print(json.dumps({"mode": "model" if args.live else "offline", **result}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
