from __future__ import annotations

from .models import Lab


def generate_bundle_docs(lab: Lab) -> dict[str, str]:
    """Return mapping of relative file paths -> file contents."""

    meta = lab.meta
    requirements = lab.requirements
    family = str(requirements.get("family", ""))
    checklist_meta = lab.checklist.get("meta", {}) if isinstance(lab.checklist, dict) else {}
    lab_name = meta.get("lab_name") or checklist_meta.get("lab_name") or ""

    start_lines: list[str] = []
    start_lines.append(f"Lab: {meta.get('lab_id', '')} - {meta.get('version', '')}")
    start_lines.append(f"Name: {lab_name}")
    start_lines.append(f"Family: {family}")
    start_lines.append("")

    start_lines.append("What this bundle contains:")
    start_lines.append("- topology/nodes.csv")
    start_lines.append("- topology/links.csv")
    start_lines.append("- addressing/*.csv")
    start_lines.append("- configs/final/*.txt")
    start_lines.append("- configs/checkpoints/*/*.txt")
    start_lines.append("- validation/checklist.json")
    start_lines.append("- validation/expected-outputs/*.txt")
    start_lines.append("")

    start_lines.append("Packet Tracer build order (recommended):")
    start_lines.append("1) Create devices from topology/nodes.csv")
    start_lines.append("2) Cable exactly as topology/links.csv")
    start_lines.append("3) Apply switch VLAN-only configs (configs/checkpoints/step-03)")
    start_lines.append("4) Apply switch trunk+access configs (configs/checkpoints/step-04)")
    start_lines.append("5) Apply router configs without DHCP (configs/checkpoints/step-05)")
    start_lines.append("6) Apply final router configs with DHCP (configs/final)")
    start_lines.append("7) Set every PC to DHCP")
    start_lines.append("")

    start_lines.append("Validation workflow:")
    start_lines.append("- Follow validation/checklist.json in order")
    start_lines.append("- For each item, run its commands and compare to the referenced validation/expected-outputs/*.txt")
    start_lines.append("")

    troubleshoot_lines: list[str] = []
    troubleshoot_lines.append("Troubleshooting decision tree (beginner-friendly):")
    troubleshoot_lines.append("")
    troubleshoot_lines.append("0) If the compiler bundle has preflight errors: fix those first (export would have been blocked).")
    troubleshoot_lines.append("1) If a PC cannot get an IP address:")
    troubleshoot_lines.append("   - Check DHCP pools on the site router (validation -> DHCP section)")
    troubleshoot_lines.append("   - Check access VLAN on the switchport (addressing/vlan-plan.csv + switch access configs)")
    troubleshoot_lines.append("2) If PCs in the same VLAN cannot ping their gateway:")
    troubleshoot_lines.append("   - Check cabling PC<->Switch and Router<->Switch")
    troubleshoot_lines.append("   - Check access VLAN on the PC port")
    troubleshoot_lines.append("3) If inter-VLAN ping fails inside a site:")
    troubleshoot_lines.append("   - Check trunk allows all VLANs (show interfaces trunk vs expected-outputs)")
    troubleshoot_lines.append("   - Check router subinterfaces exist and are up")
    troubleshoot_lines.append("4) If cross-site ping fails (hq_branch_wan only):")
    troubleshoot_lines.append("   - Check WAN cabling matches wan/wan-port-map.csv")
    troubleshoot_lines.append("   - Check OSPF neighbors and OSPF routes")
    troubleshoot_lines.append("")

    troubleshoot_lines.append("Checklist items (with expected-outputs files):")
    troubleshoot_lines.append("")
    for section in lab.checklist.get("sections", []):
        title = section.get("title", section.get("id", ""))
        troubleshoot_lines.append(f"[{title}]")
        for item in section.get("items", []):
            item_id = item.get("id", "")
            item_title = item.get("title", "")
            device = (item.get("where_to_run") or {}).get("device", "")
            cmds = item.get("commands", [])
            expected_files = item.get("expected_output_files", [])
            troubleshoot_lines.append(f"- {item_id}: {item_title}")
            if device:
                troubleshoot_lines.append(f"  Device: {device}")
            if cmds:
                troubleshoot_lines.append(f"  Commands: {', '.join(cmds)}")
            if expected_files:
                troubleshoot_lines.append(f"  Expected: {', '.join(expected_files)}")
        troubleshoot_lines.append("")

    return {
        "docs/START-HERE.txt": "\n".join(start_lines).rstrip() + "\n",
        "docs/TROUBLESHOOTING.txt": "\n".join(troubleshoot_lines).rstrip() + "\n",
    }
