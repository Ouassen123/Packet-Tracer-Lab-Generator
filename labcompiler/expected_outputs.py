from __future__ import annotations

from .constants import WAN_SUBNET_CIDR, WAN_SWITCH_NAME
from .models import Lab


def _router_id(site_index: int) -> str:
    return f"{site_index}.{site_index}.{site_index}.{site_index}"


def _site_index(site: str) -> int:
    if site == "HQ":
        return 1
    if site == "SO":
        return 1
    if site.startswith("BR"):
        return int(site[2:]) + 1
    raise ValueError(f"Unknown site: {site}")


def generate_expected_outputs(lab: Lab) -> dict[str, str]:
    """Return mapping of relative file paths -> file contents.

    These are intentionally key-lines only (beginner/grep-friendly).
    """

    role_vlan = {m.role: m.vlan_id for m in lab.role_vlan_mapping}
    vlan_ids_sorted = [v for _, v in sorted(role_vlan.items(), key=lambda x: x[1])]

    files: dict[str, str] = {}

    family = str(lab.requirements.get("family", "hq_branch_wan"))

    # Switch expected outputs
    for device in lab.devices:
        if device.type != "switch":
            continue

        if device.name == WAN_SWITCH_NAME:
            if family != "hq_branch_wan":
                continue
            # Minimal identity check
            files[f"validation/expected-outputs/{device.name}_show-interfaces-status.txt"] = "\n".join(
                [
                    "show interfaces status",
                    "Expected key lines:",
                    "- Fa0/1 connected   (HQ)",
                    "- Fa0/2.. connected (BR1..)",
                    "",
                ]
            )
            continue

        site = device.name.split("_", 1)[1]

        vlan_lines = ["show vlan brief", "Expected key lines:"]
        for role, vlan_id in sorted(role_vlan.items(), key=lambda x: x[1]):
            vlan_lines.append(f"- {vlan_id} {role.upper()}")
        vlan_lines.append("")
        files[f"validation/expected-outputs/{device.name}_show-vlan-brief.txt"] = "\n".join(vlan_lines)

        trunk = next((t for t in lab.trunk_plan if t["site"] == site), None)
        allowed = trunk["allowed_vlans"] if trunk else ",".join(str(v) for v in vlan_ids_sorted)
        files[f"validation/expected-outputs/{device.name}_show-interfaces-trunk.txt"] = "\n".join(
            [
                "show interfaces trunk",
                "Expected key lines:",
                "- Fa0/1 is trunking",
                f"- Allowed VLANs: {allowed}",
                "",
            ]
        )

        if family == "small_office" and device.name == "S_SO":
            files[f"validation/expected-outputs/{device.name}_show-interfaces-status.txt"] = "\n".join(
                [
                    "show interfaces status",
                    "Expected key lines:",
                    "- Fa0/1 connected (trunk to router)",
                    "",
                ]
            )

    # Router expected outputs
    routers = [d for d in lab.devices if d.type == "router"]
    branches = int(lab.requirements.get("branches", 0) or 0)
    expected_neighbors_by_router: dict[str, int] = {}
    if family == "hq_branch_wan" and branches == 1:
        expected_neighbors_by_router["R_HQ"] = 1
        expected_neighbors_by_router["R_BR1"] = 1
    elif family == "hq_branch_wan" and branches >= 2:
        expected_neighbors_by_router["R_HQ"] = branches
        expected_neighbors_by_router["R_BR1"] = branches
        for i in range(2, branches + 1):
            expected_neighbors_by_router[f"R_BR{i}"] = 2

    for router in routers:
        site = router.name.split("_", 1)[1]
        site_idx = _site_index(site)

        # show ip interface brief
        iface_lines = ["show ip interface brief", "Expected key lines:"]
        if family == "hq_branch_wan":
            iface_lines.append(f"- GigabitEthernet0/1 10.254.0.{1 if site=='HQ' else int(site[2:])+1} up up")
        for vlan_id in vlan_ids_sorted:
            iface_lines.append(f"- GigabitEthernet0/0.{vlan_id} 10.{site_idx}.{vlan_id}.1 up up")
        iface_lines.append("")
        files[f"validation/expected-outputs/{router.name}_show-ip-interface-brief.txt"] = "\n".join(iface_lines)

        # DHCP
        dhcp_lines = ["show ip dhcp pool", "Expected key lines:"]
        for vlan_id in vlan_ids_sorted:
            dhcp_lines.append(f"- Pool VLAN{vlan_id} (network 10.{site_idx}.{vlan_id}.0/24)")
        dhcp_lines.append("")
        files[f"validation/expected-outputs/{router.name}_show-ip-dhcp-pool.txt"] = "\n".join(dhcp_lines)

        # OSPF neighbors
        neigh_count = expected_neighbors_by_router.get(router.name)
        ospf_lines = ["show ip ospf neighbor", "Expected key lines:"]
        ospf_lines.append(f"- Router ID: {_router_id(site_idx)}")
        if family == "hq_branch_wan":
            if neigh_count is not None:
                ospf_lines.append(f"- Expected neighbor count (WAN): {neigh_count}")
            ospf_lines.append(f"- WAN subnet: {WAN_SUBNET_CIDR}")
        else:
            ospf_lines.append("- Expected neighbor count: 0 (single-router lab)")
        ospf_lines.append("")
        files[f"validation/expected-outputs/{router.name}_show-ip-ospf-neighbor.txt"] = "\n".join(ospf_lines)

        # OSPF routes
        if family == "hq_branch_wan":
            files[f"validation/expected-outputs/{router.name}_show-ip-route-ospf.txt"] = "\n".join(
                [
                    "show ip route ospf",
                    "Expected key lines:",
                    "- Remote site VLAN subnets should appear as O routes",
                    "",
                ]
            )
        else:
            files[f"validation/expected-outputs/{router.name}_show-ip-route-ospf.txt"] = "\n".join(
                [
                    "show ip route ospf",
                    "Expected key lines:",
                    "- No remote O routes are expected in a single-router lab",
                    "",
                ]
            )

    return files
