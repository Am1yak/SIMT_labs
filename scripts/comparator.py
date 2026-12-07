from typing import Any


def _ports_to_set(ports):
    return {
        (p.get("container_port", ""), p.get("host_ip", ""), str(p.get("host_port", "")))
        for p in ports
    }


def compare_snapshots(cli_snap: dict[str, Any], api_snap: dict[str, Any]):
    differences: list[str] = []

    cli_by_id = {c["id"]: c for c in cli_snap.get("containers", [])}
    api_by_id = {c["id"]: c for c in api_snap.get("containers", [])}

    cli_ids = set(cli_by_id.keys())
    api_ids = set(api_by_id.keys())

    only_in_cli = cli_ids - api_ids
    only_in_api = api_ids - cli_ids

    for cid in sorted(only_in_cli):
        differences.append(f"Container {cid[:12]} ({cli_by_id[cid]['service']}) is only in CLI.")
    for cid in sorted(only_in_api):
        differences.append(f"Container {cid[:12]} ({api_by_id[cid]['service']}) is only in API.")

    for cid in sorted(cli_ids & api_ids):
        c_cli = cli_by_id[cid]
        c_api = api_by_id[cid]
        label = f"{c_cli['service']} ({cid[:12]})"

        if c_cli.get("state") != c_api.get("state"):
            differences.append(
                f"{label}: status diff — CLI='{c_cli.get('state')}', API='{c_api.get('state')}'."
            )

        if c_cli.get("networks") != c_api.get("networks"):
            differences.append(
                f"{label}: networks diff — CLI={c_cli.get('networks')}, API={c_api.get('networks')}."
            )

        cli_ports = _ports_to_set(c_cli.get("ports", []))
        api_ports = _ports_to_set(c_api.get("ports", []))
        if cli_ports != api_ports:
            differences.append(
                f"{label}: ports diff — CLI={sorted(cli_ports)}, API={sorted(api_ports)}."
            )

    is_equal = len(differences) == 0
    return {
        "identical": is_equal,
        "status": "identical" if is_equal else "found diff",
        "compared_count": len(cli_ids & api_ids),
        "differences": differences,
    }
