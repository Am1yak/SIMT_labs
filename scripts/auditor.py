import re
import time
from collections import defaultdict
from typing import Any
import requests


def audit(snapshot: dict[str, Any], allowed_proxy_service = "nginx"):
    network_table: dict[str, list[dict[str, str]]] = defaultdict(list)
    violations = []

    for container in snapshot.get("containers", []):
        service = container["service"]
        cname = container["name"]

        for net_name, ip_addr in container.get("networks", {}).items():
            network_table[net_name].append({
                "service": service,
                "container_name": cname,
                "ip_address": ip_addr,
            })

        published_ports = container.get("ports", [])
        if service != allowed_proxy_service and published_ports:
            ports_str = ", ".join(
                f"{p['host_ip']}:{p['host_port']}->{p['container_port']}"
                for p in published_ports
            )
            violations.append(f"{cname} ('{service}') published ports: {ports_str}")

    proxy_containers = [c for c in snapshot.get("containers", []) if c["service"] == allowed_proxy_service]
    if not proxy_containers:
        violations.append(f"'{allowed_proxy_service}' not found.")
    elif not proxy_containers[0].get("ports"):
        violations.append(f"'{proxy_containers[0]['name']}' doesn`t have forwarded port to host.")

    if violations:
        status = "Found violations"
        details = "; ".join(violations)
    else:
        status = "Accepted"
        details = "Only proxy forwarded to host; service and db are isolated."

    return {
        "network_table": dict(network_table),
        "status": status,
        "violations": violations,
        "details": details,
    }


def _extract_counter(response: requests.Response):
    try:
        data = response.json()
        if isinstance(data, dict) and isinstance(data.get("hits"), int):
            return data["hits"]
    except ValueError:
        pass
    return None


def check_http_chain(url, timeout = 5.0):
    attempts = []
    for idx in (1, 2):
        start = time.perf_counter()
        try:
            resp = requests.get(url, timeout=timeout)
            elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
            counter_val = _extract_counter(resp)
            attempts.append({
                "request_num": idx,
                "url": url,
                "status_code": resp.status_code,
                "elapsed_ms": elapsed_ms,
                "counter": counter_val,
                "body_preview": resp.text.strip()[:120],
                "error": None,
            })
        except requests.RequestException as exc:
            elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
            attempts.append({
                "request_num": idx,
                "url": url,
                "status_code": None,
                "elapsed_ms": elapsed_ms,
                "counter": None,
                "body_preview": "",
                "error": str(exc),
            })

    r1, r2 = attempts[0], attempts[1]
    if r1["status_code"] == 200 and r2["status_code"] == 200:
        if r1["counter"] is not None and r2["counter"] is not None and r2["counter"] > r1["counter"]:
            chain_ok = True
            summary = (
                f"(HTTP 200): Counter inscreased from {r1['counter']} to {r2['counter']} "
                f"({r1['elapsed_ms']} ms / {r2['elapsed_ms']} ms)."
            )
        else:
            chain_ok = False
            summary = (
                f"HTTP 200 given, but no increment "
                f"(response: '{r1['body_preview']}' -> '{r2['body_preview']}')."
            )
    else:
        chain_ok = False
        summary = f"HTTP error: req1={r1['status_code'] or r1['error']}, req2={r2['status_code'] or r2['error']}."

    return {
        "passed": chain_ok,
        "summary": summary,
        "requests": attempts,
    }