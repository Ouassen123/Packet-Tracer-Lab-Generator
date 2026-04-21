from __future__ import annotations

from dataclasses import dataclass

from .constants import WAN_PORT_HQ, WAN_SUBNET_CIDR, WAN_SWITCH_NAME
from .models import Lab


@dataclass(frozen=True)
class PreflightError(Exception):
    report: dict


def _fail(report: dict) -> None:
    raise PreflightError(report=report)


def run_preflight(lab: Lab) -> dict:
    errors: list[dict] = []

    family = str(lab.requirements.get("family", "hq_branch_wan"))

    def add(code: str, message: str, **ctx: str) -> None:
        errors.append({"code": code, "message": message, "context": ctx})

    # A: Identity-locking WAN switch (hq_branch_wan only)
    if family == "hq_branch_wan":
        wan_ports = [m["wan_switch_port"] for m in lab.wan_port_map]
        if len(wan_ports) != len(set(wan_ports)):
            add("A_DUP_WAN_PORT", "Duplicate WAN switch ports detected", wan_switch=WAN_SWITCH_NAME)

        hq = next((m for m in lab.wan_port_map if m["site"] == "HQ"), None)
        if hq is None:
            add("A_MISSING_HQ", "Missing HQ WAN mapping")
        else:
            if hq["wan_switch"] != WAN_SWITCH_NAME:
                add("A_BAD_WAN_SWITCH", "HQ WAN switch name mismatch", expected=WAN_SWITCH_NAME, actual=str(hq["wan_switch"]))
            if hq["wan_switch_port"] != WAN_PORT_HQ:
                add("A_BAD_HQ_PORT", "HQ must be on Fa0/1", expected=WAN_PORT_HQ, actual=str(hq["wan_switch_port"]))
            if hq["wan_subnet"] != WAN_SUBNET_CIDR:
                add("A_BAD_WAN_SUBNET", "WAN subnet must be 10.254.0.0/24", expected=WAN_SUBNET_CIDR, actual=str(hq["wan_subnet"]))

    # C: Allowed-VLAN completeness
    expected_vlans = {m.vlan_id for m in lab.role_vlan_mapping}
    # Derive actual VLAN usage from access ports (vlan_plan rows)
    vlans_used_by_site: dict[str, set[int]] = {}
    for row in lab.vlan_plan:
        site = str(row.get("site"))
        vlan_id = row.get("vlan_id")
        if vlan_id is None:
            continue
        try:
            vid = int(vlan_id)
        except (TypeError, ValueError):
            continue
        vlans_used_by_site.setdefault(site, set()).add(vid)

    for trunk in lab.trunk_plan:
        site = str(trunk.get("site"))
        allowed_str = str(trunk.get("allowed_vlans", ""))
        allowed = {int(x) for x in allowed_str.split(",") if x.strip()}

        # Must include all VLANs actually used on access ports
        used = vlans_used_by_site.get(site, set())
        missing_used = sorted(used - allowed)
        if missing_used:
            add(
                "C_MISSING_ALLOWED_VLANS_USED",
                "Trunk allowed VLAN list missing VLANs used on access ports",
                site=site,
                missing=",".join(str(v) for v in missing_used),
            )

        # Must include all role VLANs too (even if no PCs happen to exist)
        missing_roles = sorted(expected_vlans - allowed)
        if missing_roles:
            add(
                "C_MISSING_ALLOWED_VLANS_ROLES",
                "Trunk allowed VLAN list missing role VLANs",
                site=site,
                missing=",".join(str(v) for v in missing_roles),
            )

    # D: OSPF completeness
    subnets_by_site: dict[str, set[str]] = {}
    for row in lab.ip_plan:
        site = str(row.get("site"))
        subnet = row.get("subnet")
        if isinstance(subnet, str) and subnet:
            subnets_by_site.setdefault(site, set()).add(subnet)

    for router_plan in lab.ospf_plan:
        router = str(router_plan.get("router"))
        if family == "hq_branch_wan":
            if router_plan.get("wan_subnet") != WAN_SUBNET_CIDR:
                add(
                    "D_MISSING_WAN_OSPF",
                    "OSPF plan missing WAN subnet",
                    router=router,
                    expected=WAN_SUBNET_CIDR,
                )

        site = router.split("_", 1)[1] if "_" in router else ""
        expected_site_subnets = subnets_by_site.get(site, set())
        planned_site_vlans = set(router_plan.get("site_vlans", []))

        if not expected_site_subnets:
            add("D_NO_SITE_SUBNETS", "No site VLAN subnets found in ip_plan", router=router, site=site)
        else:
            missing = sorted(expected_site_subnets - planned_site_vlans)
            if missing:
                add(
                    "D_MISSING_SITE_VLANS",
                    "OSPF plan missing one or more site VLAN subnets",
                    router=router,
                    site=site,
                    missing=";".join(missing),
                )

    status = "pass" if not errors else "fail"
    report = {"status": status, "errors": errors}

    if errors:
        _fail(report)

    return report
