from __future__ import annotations

import hashlib
from datetime import datetime, timezone

from .constants import (
    PC_MODEL,
    ROUTER_MODEL,
    SWITCH_MODEL,
    VLAN_ID_SEQUENCE,
    WAN_PORT_HQ,
    WAN_SUBNET_CIDR,
    WAN_SWITCH_NAME,
)
from .models import Device, Lab, Link, VlanRole


def _stable_lab_id(seed: int, family: str) -> str:
    h = hashlib.sha256(f"{family}:{seed}".encode("utf-8")).hexdigest()[:12]
    return f"lab-{h}"


def _normalize_spec(spec: dict) -> dict:
    seed = int(spec.get("seed", 0))
    family = spec.get("family", "hq_branch_wan")
    branches = int(spec.get("branches", 1))

    if family not in {"hq_branch_wan", "small_office"}:
        raise ValueError(f"Unsupported family: {family}")
    if family == "hq_branch_wan":
        if not (1 <= branches <= 5):
            raise ValueError("branches must be between 1 and 5")
    else:
        # small_office uses a single site and no branches
        branches = 0

    roles = spec.get("roles")
    if roles is None:
        roles = [{"name": "Sales"}, {"name": "HR"}]

    normalized_roles: list[dict] = []
    for r in roles:
        if isinstance(r, str):
            normalized_roles.append({"name": r})
        elif isinstance(r, dict) and "name" in r:
            normalized_roles.append({"name": str(r["name"]).strip(), "hosts": r.get("hosts", {})})
        else:
            raise ValueError("roles must be strings or objects with a 'name' field")

    cables = spec.get("cables")
    if not isinstance(cables, dict):
        cables = {}
    cables_normalized = {
        "access": str(cables.get("access", "straight-through")).strip(),
        "trunk": str(cables.get("trunk", "straight-through")).strip(),
        "wan": str(cables.get("wan", "straight-through")).strip(),
    }

    return {
        "seed": seed,
        "family": family,
        "branches": branches,
        "roles": normalized_roles,
        "lab_name": spec.get("lab_name", "Generated Packet Tracer Lab"),
        "cables": cables_normalized,
    }


def _site_index(site: str) -> int:
    if site == "HQ":
        return 1
    if site == "SO":
        return 1
    if site.startswith("BR"):
        return int(site[2:]) + 1
    raise ValueError(f"Unknown site: {site}")


def _vlan_subnet(site_index: int, vlan_id: int) -> str:
    return f"10.{site_index}.{vlan_id}.0/24"


def _hosts_for_role_site(role_obj: dict, site: str) -> int:
    hosts = role_obj.get("hosts")
    if not isinstance(hosts, dict):
        return 2
    val = hosts.get(site, hosts.get("default", 2))
    try:
        return int(val)
    except (TypeError, ValueError):
        return 2


def generate_lab(spec: dict) -> Lab:
    spec = _normalize_spec(spec)

    seed = spec["seed"]
    family = spec["family"]
    branches = spec["branches"]
    cables = spec.get("cables", {})
    access_cable = str(cables.get("access", "straight-through"))
    trunk_cable = str(cables.get("trunk", "straight-through"))
    wan_cable = str(cables.get("wan", "straight-through"))

    generated_at = datetime.now(tz=timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    if family == "hq_branch_wan":
        sites: list[str] = ["HQ"] + [f"BR{i}" for i in range(1, branches + 1)]
    else:
        sites = ["SO"]

    role_names = sorted({r["name"] for r in spec["roles"]}, key=lambda s: s.casefold())
    if len(role_names) > len(VLAN_ID_SEQUENCE):
        raise ValueError("Too many roles for v0 VLAN sequence")

    role_vlan_mapping = [VlanRole(role=rn, vlan_id=VLAN_ID_SEQUENCE[i]) for i, rn in enumerate(role_names)]
    vlan_ids_sorted = [m.vlan_id for m in role_vlan_mapping]

    devices: list[Device] = []
    if family == "hq_branch_wan":
        devices.append(Device(name=WAN_SWITCH_NAME, type="switch", model=SWITCH_MODEL))

    links: list[Link] = []

    wan_port_map: list[dict] = []

    for site in sites:
        devices.append(Device(name=f"R_{site}", type="router", model=ROUTER_MODEL))
        devices.append(Device(name=f"S_{site}", type="switch", model=SWITCH_MODEL))

        links.append(
            Link(
                a_device=f"R_{site}",
                a_port="G0/0",
                b_device=f"S_{site}",
                b_port="Fa0/1",
                cable_type=trunk_cable,
            )
        )

        if family == "hq_branch_wan":
            if site == "HQ":
                wan_port = WAN_PORT_HQ
                wan_ip = "10.254.0.1"
            else:
                branch_num = int(site[2:])
                wan_port = f"Fa0/{branch_num + 1}"
                wan_ip = f"10.254.0.{branch_num + 1}"

            links.append(
                Link(
                    a_device=f"R_{site}",
                    a_port="G0/1",
                    b_device=WAN_SWITCH_NAME,
                    b_port=wan_port,
                    cable_type=wan_cable,
                )
            )

            wan_port_map.append(
                {
                    "site": site,
                    "router": f"R_{site}",
                    "router_iface": "G0/1",
                    "wan_switch": WAN_SWITCH_NAME,
                    "wan_switch_port": wan_port,
                    "wan_ip": wan_ip,
                    "wan_subnet": WAN_SUBNET_CIDR,
                }
            )

    trunk_plan: list[dict] = []
    vlan_plan: list[dict] = []
    ip_plan: list[dict] = []

    role_objs_by_name = {r["name"]: r for r in spec["roles"]}

    pcs_per_site_total: dict[str, int] = {}
    for site in sites:
        total = 0
        for rn in role_names:
            total += max(0, _hosts_for_role_site(role_objs_by_name.get(rn, {"name": rn}), site))
        pcs_per_site_total[site] = total

    for site, total in pcs_per_site_total.items():
        # Cisco 2960 has Fa0/1..Fa0/24. We reserve Fa0/1 for trunk.
        if total > 23:
            raise ValueError(f"Too many PCs for site {site} ({total}); v0 supports max 23 PCs per site")

    for site in sites:
        trunk_plan.append(
            {
                "site": site,
                "switch": f"S_{site}",
                "trunk_port": "Fa0/1",
                "allowed_vlans": ",".join(str(v) for v in vlan_ids_sorted),
                "native_vlan": 1,
            }
        )

        site_idx = _site_index(site)
        for role_vlan in role_vlan_mapping:
            ip_plan.append(
                {
                    "site": site,
                    "role": role_vlan.role,
                    "vlan_id": role_vlan.vlan_id,
                    "subnet": _vlan_subnet(site_idx, role_vlan.vlan_id),
                    "gateway": f"10.{site_idx}.{role_vlan.vlan_id}.1",
                    "dhcp": "enabled",
                }
            )

        # PC generation and access-port assignment (DHCP-only)
        port_num = 2
        for role_vlan in sorted(role_vlan_mapping, key=lambda r: r.vlan_id):
            pc_count = max(0, _hosts_for_role_site(role_objs_by_name.get(role_vlan.role, {"name": role_vlan.role}), site))
            for i in range(1, pc_count + 1):
                pc_name = f"PC_{site}_{role_vlan.role}_{i:02d}"
                devices.append(Device(name=pc_name, type="pc", model=PC_MODEL))
                access_port = f"Fa0/{port_num}"
                links.append(
                    Link(
                        a_device=pc_name,
                        a_port="Fa0",
                        b_device=f"S_{site}",
                        b_port=access_port,
                        cable_type=access_cable,
                    )
                )
                vlan_plan.append(
                    {
                        "site": site,
                        "switch": f"S_{site}",
                        "role": role_vlan.role,
                        "vlan_id": role_vlan.vlan_id,
                        "pc": pc_name,
                        "access_port": access_port,
                        "addressing": "dhcp",
                    }
                )
                port_num += 1

    ospf_plan: list[dict] = []
    for site in sites:
        site_idx = _site_index(site)
        ospf_plan_row = {
            "router": f"R_{site}",
            "process_id": 1,
            "area": 0,
            "site_vlans": [_vlan_subnet(site_idx, rv.vlan_id) for rv in role_vlan_mapping],
        }
        if family == "hq_branch_wan":
            ospf_plan_row["wan_subnet"] = WAN_SUBNET_CIDR
        ospf_plan.append(ospf_plan_row)

    ping_matrix: list[dict] = []
    if len(role_vlan_mapping) >= 2:
        a = sorted(role_vlan_mapping, key=lambda r: r.vlan_id)[0]
        b = sorted(role_vlan_mapping, key=lambda r: r.vlan_id)[1]
        ping_matrix.append(
            {
                "from": f"PC_HQ_{a.role}_01",
                "to": f"PC_HQ_{b.role}_01",
                "purpose": "Inter-VLAN (same site)",
            }
        )
        if family == "hq_branch_wan" and branches >= 1:
            ping_matrix.append(
                {
                    "from": f"PC_HQ_{a.role}_01",
                    "to": f"PC_BR1_{a.role}_01",
                    "purpose": "Same VLAN (cross-site)",
                }
            )
        if family == "small_office":
            ping_matrix[0]["from"] = f"PC_SO_{a.role}_01"
            ping_matrix[0]["to"] = f"PC_SO_{b.role}_01"

    identity_items: list[dict] = []
    if family == "hq_branch_wan":
        identity_items.append(
            {
                "id": "wan_port_map_matches",
                "title": "WAN switch port map matches branch identities",
                "why_it_matters": "Avoids BR identity swaps and broken OSPF adjacency.",
                "where_to_run": {"device": WAN_SWITCH_NAME, "type": "switch"},
                "commands": ["show interfaces status"],
                "expected_output_files": [f"validation/expected-outputs/{WAN_SWITCH_NAME}_show-interfaces-status.txt"],
                "common_failures": ["Router connected to wrong WAN switch port"],
                "next_steps": ["Compare against wan/wan-port-map.csv"],
            }
        )
    else:
        identity_items.append(
            {
                "id": "small_office_trunk_link",
                "title": "Router-to-switch trunk link is connected",
                "why_it_matters": "If the trunk link is down, VLANs and router-on-a-stick will not work.",
                "where_to_run": {"device": "S_SO", "type": "switch"},
                "commands": ["show interfaces status"],
                "expected_output_files": ["validation/expected-outputs/S_SO_show-interfaces-status.txt"],
                "common_failures": ["Wrong cable/port for trunk"],
                "next_steps": ["Verify cabling against topology/links.csv"],
            }
        )

    vlan_trunk_items: list[dict] = []
    dhcp_items: list[dict] = []
    ospf_items: list[dict] = []

    for site in sites:
        sw = f"S_{site}"
        vlan_trunk_items.append(
            {
                "id": f"{sw}_vlans_present",
                "title": f"VLANs exist on {sw}",
                "why_it_matters": "If VLANs are missing, access ports will not segment roles correctly.",
                "where_to_run": {"device": sw, "type": "switch"},
                "commands": ["show vlan brief"],
                "expected_output_files": [f"validation/expected-outputs/{sw}_show-vlan-brief.txt"],
                "common_failures": ["VLAN not created"],
                "next_steps": ["Compare against addressing/role-vlan-mapping.csv"],
            }
        )
        vlan_trunk_items.append(
            {
                "id": f"{sw}_trunk_allows_all_role_vlans",
                "title": f"Trunk allows all role VLANs on {sw}",
                "why_it_matters": "Missing VLANs on the trunk breaks router-on-a-stick inter-VLAN routing.",
                "where_to_run": {"device": sw, "type": "switch"},
                "commands": ["show interfaces trunk"],
                "expected_output_files": [f"validation/expected-outputs/{sw}_show-interfaces-trunk.txt"],
                "common_failures": ["Allowed VLAN list missing a required VLAN"],
                "next_steps": ["Compare against addressing/trunk-plan.csv and addressing/vlan-plan.csv"],
            }
        )

        r = f"R_{site}"
        dhcp_items.append(
            {
                "id": f"{r}_dhcp_pools_exist",
                "title": f"DHCP pools exist on {r}",
                "why_it_matters": "PCs are DHCP-only in v0. If DHCP fails, hosts cannot communicate.",
                "where_to_run": {"device": r, "type": "router"},
                "commands": ["show ip dhcp pool"],
                "expected_output_files": [f"validation/expected-outputs/{r}_show-ip-dhcp-pool.txt"],
                "common_failures": ["Wrong pool network or excluded range"],
                "next_steps": ["Compare against addressing/ip-plan.csv"],
            }
        )

        if family == "hq_branch_wan":
            ospf_items.append(
                {
                    "id": f"{r}_ospf_neighbors",
                    "title": f"OSPF neighbors are FULL on {r}",
                    "why_it_matters": "Without OSPF neighbors, sites cannot route to each other.",
                    "where_to_run": {"device": r, "type": "router"},
                    "commands": ["show ip ospf neighbor"],
                    "expected_output_files": [f"validation/expected-outputs/{r}_show-ip-ospf-neighbor.txt"],
                    "common_failures": ["WAN interface down", "Missing OSPF network statement"],
                    "next_steps": ["Compare against plans.ospf_plan in lab.json"],
                }
            )
            ospf_items.append(
                {
                    "id": f"{r}_ospf_routes",
                    "title": f"OSPF routes include remote VLANs on {r}",
                    "why_it_matters": "Even with neighbors up, missing routes means missing advertisements.",
                    "where_to_run": {"device": r, "type": "router"},
                    "commands": ["show ip route ospf"],
                    "expected_output_files": [f"validation/expected-outputs/{r}_show-ip-route-ospf.txt"],
                    "common_failures": ["Not advertising a VLAN subnet"],
                    "next_steps": ["Compare against addressing/ip-plan.csv"],
                }
            )
        else:
            ospf_items.append(
                {
                    "id": f"{r}_ospf_configured",
                    "title": f"OSPF is configured on {r} (0 neighbors expected)",
                    "why_it_matters": "In a single-router lab, OSPF is only used to practice the workflow; no neighbors are expected.",
                    "where_to_run": {"device": r, "type": "router"},
                    "commands": ["show ip ospf neighbor"],
                    "expected_output_files": [f"validation/expected-outputs/{r}_show-ip-ospf-neighbor.txt"],
                    "common_failures": ["OSPF process not running", "Missing OSPF network statement"],
                    "next_steps": ["Compare against plans.ospf_plan in lab.json"],
                }
            )
            ospf_items.append(
                {
                    "id": f"{r}_ospf_routes_expected_empty",
                    "title": f"No remote OSPF routes are expected on {r}",
                    "why_it_matters": "Single-router lab: an empty OSPF route table is normal.",
                    "where_to_run": {"device": r, "type": "router"},
                    "commands": ["show ip route ospf"],
                    "expected_output_files": [f"validation/expected-outputs/{r}_show-ip-route-ospf.txt"],
                    "common_failures": [],
                    "next_steps": [],
                }
            )

    checklist = {
        "meta": {
            "lab_id": _stable_lab_id(seed=seed, family=family),
            "lab_name": spec["lab_name"],
            "seed": seed,
            "generated_at": generated_at,
            "version": "0.1",
        },
        "context": {
            "family": family,
            "branches": branches,
            "wan_subnet": WAN_SUBNET_CIDR if family == "hq_branch_wan" else "",
            "ospf": {"process_id": 1, "area": 0},
        },
        "sections": [
            {"id": "identity_cabling", "title": "Identity & Cabling", "items": identity_items},
            {"id": "vlan_trunk", "title": "VLAN & Trunk Checks", "items": vlan_trunk_items},
            {"id": "dhcp", "title": "DHCP Checks", "items": dhcp_items},
            {"id": "ospf", "title": "OSPF Checks", "items": ospf_items},
            {
                "id": "ping_scoreboard",
                "title": "Ping Scoreboard",
                "items": [
                    {
                        "id": "execute_ping_matrix",
                        "title": "Execute ping matrix",
                        "why_it_matters": "Validates end-to-end connectivity (VLAN, DHCP, OSPF).",
                        "where_to_run": {"device": "PC", "type": "pc"},
                        "commands": [],
                        "expected_output_files": [],
                        "common_failures": ["Wrong VLAN on access port", "Default gateway incorrect"],
                        "next_steps": ["Use validation/ping-matrix.csv"],
                    }
                ],
            },
        ],
    }

    meta = {
        "lab_id": _stable_lab_id(seed=seed, family=family),
        "seed": seed,
        "generated_at": generated_at,
        "version": "0.1",
    }

    requirements = {
        "family": family,
        "branches": branches,
        "roles": role_names,
        "wan_subnet": WAN_SUBNET_CIDR if family == "hq_branch_wan" else "",
        "models": {"router": ROUTER_MODEL, "switch": SWITCH_MODEL, "pc": PC_MODEL},
        "pc_addressing": "dhcp-only",
    }

    return Lab(
        meta=meta,
        requirements=requirements,
        devices=devices,
        links=links,
        role_vlan_mapping=role_vlan_mapping,
        vlan_plan=vlan_plan,
        trunk_plan=trunk_plan,
        wan_port_map=wan_port_map,
        ospf_plan=ospf_plan,
        ip_plan=ip_plan,
        checklist=checklist,
        ping_matrix=ping_matrix,
    )
