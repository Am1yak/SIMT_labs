from config import normalize_ports, SSH_HOST, SSH_PORT, SSH_USER, COMPOSE_PROJECT, build_snapshot
import json
import re 
import paramiko

def _exec_ssh(client: paramiko.SSHClient, command):
    _, stdout, stderr = client.exec_command(command)
    exit_code = stdout.channel.recv_exit_status()
    out = stdout.read().decode("utf-8").strip()
    err = stderr.read().decode("utf-8").strip()
    if exit_code != 0:
        raise RuntimeError(f"Command error '{command}': {err}")
    return out

def _parse_docker_port(port_output: str):
    bindings = []
    for line in port_output.splitlines():
        line = line.strip()
        if not line or "->" not in line:
            continue
        container_port, host_part = [part.strip() for part in line.split("->", 1)]
        match = re.match(r"^(\[.*\]|[^:]+):(\d+)$", host_part) 
        if match:
            host_ip = match.group(1).strip("[]")
            host_port = match.group(2)
            bindings.append({
                "container_port": container_port,
                "host_ip": host_ip,
                "host_port": host_port
            })
    return normalize_ports(bindings)
            
def collect_cli():
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(hostname=SSH_HOST, port=SSH_PORT, username=SSH_USER)
    
    try: 
        hostname = _exec_ssh(ssh, "hostname")
        
        ps_cmd = (
            f"docker ps -a --no-trunc "
            f"--filter label=com.docker.compose.project={COMPOSE_PROJECT} "
            f"--format '{{{{.ID}}}}'"
        )
        ids_raw = _exec_ssh(ssh, ps_cmd)
        container_ids = [cid.strip() for cid in ids_raw.splitlines() if cid.strip()]
        
        if not container_ids:
            return build_snapshot("cli", hostname, COMPOSE_PROJECT, [])
        
        fmt = (
            '{{.Id}}|'
            '{{index .Config.Labels "com.docker.compose.service"}}|'
            '{{.Name}}|'
            '{{.Config.Image}}|'
            '{{.State.Status}}|'
            '{{.State.StartedAt}}|'
            '{{json .NetworkSettings.Networks}}'
        )
        inspect_cmd = f"docker inspect --format '{fmt}' {' '.join(container_ids)}"
        inspect_raw = _exec_ssh(ssh, inspect_cmd)
        
        containers = []
        for line in inspect_raw.splitlines():
            if not line.strip():
                continue
            cid, service, name, image, state, started_at, nets_json = line.split("|", 6)
            
            nets_data = json.loads(nets_json) if nets_json else {}
            networks = {
                net_name: net_info.get("IPAddress", "")
                for net_name, net_info in sorted(nets_data.items())
            }
            
            port_out = _exec_ssh(ssh, f"docker port {cid}")
            ports = _parse_docker_port(port_out)
            
            containers.append({
                "service": service,
                "id": cid,
                "name": name.lstrip("/"),
                "image": image,
                "state": state.lower(),
                "started_at": started_at,
                "networks": networks,
                "ports": ports
            })
            
        return build_snapshot("cli", hostname, COMPOSE_PROJECT, containers)
    finally:
        ssh.close()
    
