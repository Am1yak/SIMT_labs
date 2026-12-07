from pathlib import Path
from config import PROXY_URL
from cli_collector import collect_cli
from api_collector import collect_via_api
from auditor import audit, check_http_chain
from comparator import compare_snapshots
from exporter import save_inventory_json, save_report_csv


def main() -> None:
    base_dir = Path(__file__).resolve().parent

    cli_snapshot = collect_cli()
    api_snapshot = collect_via_api()

    net_audit = audit(api_snapshot)
    print("=== Table: network -> containers ===")
    for net_name, members in net_audit["network_table"].items():
        print(f"Network: {net_name}")
        for m in members:
            print(f"  - {m['service']} ({m['container_name']}): {m['ip_address']}")
    print(f"Ports check result: {net_audit['status']} ({net_audit['details']})\n")

    http_check = check_http_chain(PROXY_URL)
    print("=== HTTP chain check (nginx -> app -> redis) ===")
    for req in http_check["requests"]:
        print(
            f"  Request #{req['request_num']}: status={req['status_code']}, "
            f"time={req['elapsed_ms']} ms, counter={req['counter']}, response='{req['body_preview']}'"
        )
    print(f"Summary: {http_check['summary']}\n")

    comparison = compare_snapshots(cli_snapshot, api_snapshot)
    print("=== Diff check CLI and API ===")
    print(f"Status: {comparison['status']} (containers checked: {comparison['compared_count']})")
    if comparison["differences"]:
        for diff in comparison["differences"]:
            print(f"  ! {diff}")
    print()

    inv_path = save_inventory_json(api_snapshot, base_dir / "inventory.json")
    rep_path = save_report_csv(api_snapshot, net_audit, http_check, comparison, base_dir / "report.csv")
    print("=== Results saved ===")
    print(f"Inventory: {inv_path}")
    print(f"Results summary: {rep_path}")


if __name__ == "__main__":
    main()
