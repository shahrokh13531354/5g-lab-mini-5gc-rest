import os
import requests
import uuid
from typing import Any, Dict, Optional


def url(service_env: str, path: str) -> str:
    base = os.environ.get(service_env, "").rstrip("/")
    if not base:
        raise RuntimeError(f"Missing env var: {service_env}")
    if not path.startswith("/"):
        path = "/" + path
    return f"{base}{path}"


def new_trace_id() -> str:
    """Create a correlation id you can follow in Wireshark across NFs."""
    return str(uuid.uuid4())


def mk_headers(trace_id: Optional[str] = None, extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """
    Wireshark-friendly headers:
      - Disable compression so JSON is readable (no gzip)
      - Add correlation header to follow a flow end-to-end
    """
    h: Dict[str, str] = {
        "Accept-Encoding": "identity",
        "User-Agent": "mini-5gc-rest/wireshark-mode",
        "Accept": "application/json",
    }
    if trace_id:
        h["X-Trace-Id"] = trace_id
    if extra:
        h.update(extra)
    return h


def post(service_env: str, path: str, payload: Dict[str, Any], timeout: float = 3.0, headers: Optional[Dict[str, str]] = None):
    r = requests.post(url(service_env, path), json=payload, headers=headers, timeout=timeout)
    r.raise_for_status()
    return r.json()


def get(service_env: str, path: str, timeout: float = 3.0, headers: Optional[Dict[str, str]] = None):
    r = requests.get(url(service_env, path), headers=headers, timeout=timeout)
    r.raise_for_status()
    return r.json()


def delete(service_env: str, path: str, timeout: float = 3.0, headers: Optional[Dict[str, str]] = None):
    r = requests.delete(url(service_env, path), headers=headers, timeout=timeout)
    r.raise_for_status()
    return r.json()


def patch(service_env: str, path: str, payload: Dict[str, Any], timeout: float = 3.0, headers: Optional[Dict[str, str]] = None):
    r = requests.patch(url(service_env, path), json=payload, headers=headers, timeout=timeout)
    r.raise_for_status()
    return r.json()
