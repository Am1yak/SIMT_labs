from config import SSH_USER, SSH_HOST, COMPOSE_PROJECT, normalize_ports, build_snapshot
import docker

def collect_via_api():
    base_url = f"ssh://{SSH_USER}@{SSH_HOST}"
    client = docker.DockerClient(base_url=base_url, use_ssh_client=True)
    
    try:
        info = client.info()
        hostname = info.get("Name", SSH_HOST)
        
        raw_containers = client.containers.list(
            all=True,
            filters={"label": f"com.docker.compose.project={COMPOSE_PROJECT}"}
        )
        
        containers = []
        for container in raw_containers:
            attrs = container.attrs
            labels = attrs.get("Config", {}).get("Labels") or {}
            service = labels.get("com.docker.compose.service", "")
            image = attrs.get("Config", {}).get("Image", "")
            state_obj = attrs.get("State", {})
            net_settings = attrs.get("NetworkSettings", {})
            
            ports_data = net_settings.get("Ports") or {}
            nets_data = net_settings.get("Networks") or {}
            networks = {
                net_name: net_info.get("IPAddress", "")
                for net_name, net_info in sorted(nets_data.items())
            }
            
            raw_ports = []
            for container_port, bindings in ports_data.items():
                if not bindings:
                    continue
                
                if isinstance(bindings, (list, tuple)):
                    bindings_list = bindings
                else:
                    bindings_list = [bindings]

                for b in bindings_list:
                    if isinstance(b, dict):
                        raw_ports.append({
                            "container_port": container_port,
                            "host_ip": b.get("HostIp", "").strip("[]"),
                            "host_port": str(b.get("HostPort", "")),
                        })
                    elif isinstance(b, str):
                        host_ip, _, host_port = b.rpartition(":")
                        raw_ports.append({
                            "container_port": container_port,
                            "host_ip": host_ip.strip("[]") or "0.0.0.0",
                            "host_port": host_port,
                        })
                    
            containers.append({
                "service": service,
                "id": attrs.get("Id", ""),
                "name": attrs.get("Name", "").lstrip('/'),
                "image": image,
                "state": state_obj.get("Status", "").lower(),
                "started_at": state_obj.get("StartedAt", ""),
                "networks": networks,
                "ports": normalize_ports(raw_ports) 
            })
            
        return build_snapshot("api", hostname, COMPOSE_PROJECT, containers)
    finally:
        client.close()