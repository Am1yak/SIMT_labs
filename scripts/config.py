from datetime import datetime, timezone
from typing import Any

SSH_HOST = "127.0.0.1"
SSH_PORT = 22
SSH_USER = "ren_gatou"
COMPOSE_PROJECT = "simt"
PROXY_URL = "http://127.0.0.1:8080/ping"

def build_snapshot(source, hostname, project, containers):
    sorted_conteiners = sorted(containers, key=lambda c: c["service"])
    return {
        "source": source,
        "hostname": hostname,
        "project": project,
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "containers": sorted_conteiners
    }
    
def normalize_ports(raw_ports):
    return sorted(
        raw_ports,
        key=lambda p: (p["container_port"], p["host_ip"], p["host_port"])
    )