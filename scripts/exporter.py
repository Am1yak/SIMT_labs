import csv
import json
from pathlib import Path
from typing import Any


def save_inventory_json(snapshot: dict[str, Any], filepath: str | Path = "inventory.json"):
    out_path = Path(filepath)
    with out_path.open("w", encoding="utf-8") as f:
        json.dump(snapshot, f, indent=2, ensure_ascii=False)
    return out_path.resolve()


def save_report_csv(
    snapshot: dict[str, Any],
    net_audit: dict[str, Any],
    http_check: dict[str, Any],
    comparison: dict[str, Any],
    filepath: str | Path = "report.csv",
):
    out_path = Path(filepath)
    r1, r2 = http_check["requests"][0], http_check["requests"][1]

    rows = [
        {
            "check_id": "1_inventory",
            "check_name": "Data gather (CLI and API)",
            "status": "Done",
            "details": f"Host: {snapshot['hostname']}; project: {snapshot['project']}; containers: {len(snapshot['containers'])}",
        },
        {
            "check_id": "2_network_ports",
            "check_name": "Audition",
            "status": net_audit["status"],
            "details": net_audit["details"],
        },
        {
            "check_id": "3_http_req_1",
            "check_name": "HTTP request №1",
            "status": f"HTTP {r1['status_code']}" if r1["status_code"] else "error",
            "details": f"URL: {r1['url']}; time: {r1['elapsed_ms']} ms; counter: {r1['counter']}",
        },
        {
            "check_id": "4_http_req_2",
            "check_name": "HTTP request №2",
            "status": f"HTTP {r2['status_code']}" if r2["status_code"] else "error",
            "details": f"URL: {r2['url']}; time: {r2['elapsed_ms']} ms; counter: {r2['counter']}",
        },
        {
            "check_id": "5_service_chain",
            "check_name": "Chain test: nginx -> app -> redis",
            "status": "approved" if http_check["passed"] else "not approved",
            "details": http_check["summary"],
        },
        {
            "check_id": "6_cli_api_diff",
            "check_name": "Diff check",
            "status": comparison["status"],
            "details": "; ".join(comparison["differences"]) if comparison["differences"] else f"Compared {comparison['compared_count']} containers without diff.",
        },
    ]

    with out_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["check_id", "check_name", "status", "details"])
        writer.writeheader()
        writer.writerows(rows)

    return out_path.resolve()