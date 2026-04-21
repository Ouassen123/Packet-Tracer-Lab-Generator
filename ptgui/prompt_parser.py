from __future__ import annotations

import re


def parse_prompt(prompt: str) -> dict:
    p = (prompt or "").strip().casefold()
    out: dict = {}

    if not p:
        return out

    # family
    if any(k in p for k in ["wan", "branch", "branches", "hq", "siege", "siège"]):
        out["family"] = "hq_branch_wan"
    if any(k in p for k in ["small office", "small_office", "bureau", "petit bureau", "so"]):
        out["family"] = "small_office"

    # seed
    m = re.search(r"\bseed\s*[:=]?\s*(\d+)\b", p)
    if m:
        out["seed"] = int(m.group(1))

    # branches/sites
    m = re.search(r"\b(\d+)\s*(branches?|branch|sites?|agences?|succursales?)\b", p)
    if m:
        out["branches"] = int(m.group(1))

    # vlan count
    m = re.search(r"\b(\d+)\s*(vlans?|vlan)\b", p)
    if m:
        out["vlan_count"] = int(m.group(1))

    # pcs per vlan
    m = re.search(r"\b(\d+)\s*(pcs?|pc)\s*(?:per|par|\/)?\s*(?:vlan|vlans?)\b", p)
    if m:
        out["pcs_per_vlan"] = int(m.group(1))
    else:
        m = re.search(r"\bpcs?_per_vlan\s*[:=]?\s*(\d+)\b", p)
        if m:
            out["pcs_per_vlan"] = int(m.group(1))

    # fallbacks
    if "family" not in out:
        out["family"] = "small_office"

    return out
