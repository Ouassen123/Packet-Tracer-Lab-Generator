from __future__ import annotations

from dataclasses import dataclass

from .constants import WAN_SUBNET_CIDR
from .models import Lab


@dataclass(frozen=True)
class SynthesizedConfigs:
    final: dict[str, str]
    checkpoints: dict[str, dict[str, str]]


def _router_id(site_index: int) -> str:
    return f"{site_index}.{site_index}.{site_index}.{site_index}"


def _site_index_from_router(router_name: str) -> int:
    if router_name == "R_HQ":
        return 1
    if router_name == "R_SO":
        return 1
    if router_name.startswith("R_BR"):
        return int(router_name[4:]) + 1
    raise ValueError(f"Unknown router: {router_name}")


def _cidr_to_wildcard(cidr: str) -> tuple[str, str]:
    network, prefix_str = cidr.split("/")
    prefix = int(prefix_str)
    if prefix != 24:
        raise ValueError("v0 only supports /24")
    return network, "0.0.0.255"


def _subiface_block(gateway: str, vlan_id: int) -> str:
    return "\n".join(
        [
            f"interface GigabitEthernet0/0.{vlan_id}",
            f" encapsulation dot1Q {vlan_id}",
            f" ip address {gateway} 255.255.255.0",
            " no shutdown",
            " exit",
        ]
    )


def _dhcp_block(site_index: int, vlan_id: int) -> str:
    subnet_base = f"10.{site_index}.{vlan_id}"
    return "\n".join(
        [
            f"ip dhcp excluded-address {subnet_base}.1 {subnet_base}.20",
            f"ip dhcp pool VLAN{vlan_id}",
            f" network {subnet_base}.0 255.255.255.0",
            f" default-router {subnet_base}.1",
            " dns-server 8.8.8.8",
            " exit",
        ]
    )


def _ospf_block(router_name: str, site_vlans: list[str], *, include_wan: bool) -> str:
    site_index = _site_index_from_router(router_name)

    if router_name == "R_HQ":
        priority = 200
    elif router_name == "R_BR1":
        priority = 100
    else:
        priority = 1

    lines: list[str] = [
        "router ospf 1",
        f" router-id {_router_id(site_index)}",
        " passive-interface default",
        " no passive-interface GigabitEthernet0/0",
    ]

    if include_wan:
        lines.append(" no passive-interface GigabitEthernet0/1")
        wan_net, wan_wc = _cidr_to_wildcard(WAN_SUBNET_CIDR)
        lines.append(f" network {wan_net} {wan_wc} area 0")

    for cidr in site_vlans:
        net, wc = _cidr_to_wildcard(cidr)
        lines.append(f" network {net} {wc} area 0")

    lines.extend([" exit", ""]) 

    if not include_wan:
        return "\n".join(lines)

    wan_iface = "\n".join(
        [
            "interface GigabitEthernet0/1",
            f" ip ospf priority {priority}",
            " no shutdown",
            " exit",
        ]
    )

    return wan_iface + "\n" + "\n".join(lines)


def synthesize_configs(lab: Lab) -> SynthesizedConfigs:
    final: dict[str, str] = {}
    checkpoints: dict[str, dict[str, str]] = {"step-03": {}, "step-04": {}, "step-05": {}}

    routers = [d.name for d in lab.devices if d.type == "router"]
    switches = [d.name for d in lab.devices if d.type == "switch" and d.name != "S_WAN"]

    role_vlan = {m.role: m.vlan_id for m in lab.role_vlan_mapping}

    trunk_by_site = {t["site"]: t for t in lab.trunk_plan}
    access_ports_by_site: dict[str, list[dict]] = {}
    for row in lab.vlan_plan:
        if "access_port" not in row:
            continue
        access_ports_by_site.setdefault(row["site"], []).append(row)

    ospf_by_router = {o["router"]: o for o in lab.ospf_plan}
    wan_by_site = {m["site"]: m for m in lab.wan_port_map}
    family = str(lab.requirements.get("family", "hq_branch_wan"))

    for switch in switches:
        site = switch.split("_", 1)[1]

        vlan_lines: list[str] = [f"hostname {switch}", ""]
        for role, vlan_id in sorted(role_vlan.items(), key=lambda x: x[1]):
            vlan_lines.extend([f"vlan {vlan_id}", f" name {role.upper()}", " exit", ""])

        trunk = trunk_by_site[site]
        trunk_lines = [
            f"interface FastEthernet0/1",
            " switchport mode trunk",
            f" switchport trunk allowed vlan {trunk['allowed_vlans']}",
            " no shutdown",
            " exit",
            "",
        ]

        access_lines: list[str] = []
        for ap in sorted(access_ports_by_site.get(site, []), key=lambda r: (int(r["vlan_id"]), str(r.get("access_port")))):
            access_lines.extend(
                [
                    f"interface {ap['access_port']}",
                    " switchport mode access",
                    f" switchport access vlan {ap['vlan_id']}",
                    " no shutdown",
                    " exit",
                    "",
                ]
            )

        final[switch] = "\n".join(vlan_lines + trunk_lines + access_lines).strip() + "\n"

        checkpoints["step-03"][switch] = "\n".join(vlan_lines).strip() + "\n"
        checkpoints["step-04"][switch] = "\n".join(vlan_lines + trunk_lines).strip() + "\n"

    for router in routers:
        site = router.split("_", 1)[1]
        if site in {"HQ", "SO"}:
            site_index = 1
        else:
            site_index = int(site[2:]) + 1

        role_rows = [row for row in lab.ip_plan if row["site"] == site]
        subif_blocks = [
            _subiface_block(gateway=r["gateway"], vlan_id=int(r["vlan_id"])) for r in sorted(role_rows, key=lambda x: int(x["vlan_id"]))
        ]

        dhcp_blocks = [
            _dhcp_block(site_index=site_index, vlan_id=int(r["vlan_id"])) for r in sorted(role_rows, key=lambda x: int(x["vlan_id"]))
        ]

        ospf = ospf_by_router[router]
        include_wan = family == "hq_branch_wan"
        ospf_block = _ospf_block(router_name=router, site_vlans=list(ospf["site_vlans"]), include_wan=include_wan)

        base = [
            f"hostname {router}",
            "no ip domain-lookup",
            "",
            "interface GigabitEthernet0/0",
            " no shutdown",
            " exit",
            "",
        ]

        if include_wan:
            wan = wan_by_site[site]
            wan_ip = wan["wan_ip"]
            base.extend(
                [
                    "interface GigabitEthernet0/1",
                    f" ip address {wan_ip} 255.255.255.0",
                    " no shutdown",
                    " exit",
                    "",
                ]
            )

        final[router] = ("\n".join(base) + "\n" + "\n\n".join(subif_blocks) + "\n\n" + "\n\n".join(dhcp_blocks) + "\n\n" + ospf_block).strip() + "\n"

        checkpoints["step-05"][router] = ("\n".join(base) + "\n" + "\n\n".join(subif_blocks) + "\n\n" + ospf_block).strip() + "\n"

    return SynthesizedConfigs(final=final, checkpoints=checkpoints)
