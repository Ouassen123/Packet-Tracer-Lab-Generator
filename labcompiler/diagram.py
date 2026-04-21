from __future__ import annotations

import html
import math
import re
from dataclasses import dataclass

from .models import Lab


@dataclass(frozen=True)
class _NodeStyle:
    w: int
    h: int
    fill: str
    stroke: str


_STYLES: dict[str, _NodeStyle] = {
    "router": _NodeStyle(w=160, h=54, fill="#DBEAFE", stroke="#1D4ED8"),
    "switch": _NodeStyle(w=160, h=54, fill="#DCFCE7", stroke="#15803D"),
    "pc": _NodeStyle(w=140, h=46, fill="#FEF9C3", stroke="#A16207"),
    "wan_switch": _NodeStyle(w=200, h=54, fill="#FCE7F3", stroke="#BE185D"),
}


@dataclass(frozen=True)
class _LinkStyle:
    stroke: str
    stroke_width: int


_LINK_STYLES: dict[str, _LinkStyle] = {
    "access": _LinkStyle(stroke="#9CA3AF", stroke_width=2),
    "trunk": _LinkStyle(stroke="#2563EB", stroke_width=3),
    "wan": _LinkStyle(stroke="#BE185D", stroke_width=3),
}


_LINK_DASHARRAY: dict[str, str] = {
    "access": "",
    "trunk": "8,4",
    "wan": "3,3",
}


def _normalize_cable_type(cable_type: str) -> str:
    s = str(cable_type or "").strip().casefold()
    s = s.replace("_", "-")
    s = s.replace("copper ", "")
    s = s.replace("copper-", "")
    s = s.replace("ethernet ", "")
    if s in {"straight", "straight through", "straight-through", "droit"}:
        return "straight-through"
    if s in {"cross", "crossover", "croise", "croisé", "croisee", "croisée"}:
        return "crossover"
    if s in {"fiber", "fibre"}:
        return "fiber"
    if not s:
        return "straight-through"
    return s


_CABLE_COLORS: dict[str, str] = {
    "straight-through": "#16A34A",
    "crossover": "#F97316",
    "fiber": "#7C3AED",
    "serial": "#DC2626",
}


def _cable_color(cable_type: str) -> str:
    key = _normalize_cable_type(cable_type)
    return _CABLE_COLORS.get(key, "#6B7280")


def _cable_display_name(cable_type: str) -> str:
    key = _normalize_cable_type(cable_type)
    if key == "straight-through":
        return "Straight-through"
    if key == "crossover":
        return "Crossover"
    if key == "fiber":
        return "Fiber"
    if key == "serial":
        return "Serial"
    return key


def _cable_short_name(cable_type: str) -> str:
    key = _normalize_cable_type(cable_type)
    if key == "straight-through":
        return "ST"
    if key == "crossover":
        return "X"
    if key == "fiber":
        return "F"
    if key == "serial":
        return "S"
    return key[:6]


def _infer_site(device_name: str) -> str | None:
    if device_name.startswith("R_") or device_name.startswith("S_"):
        return device_name.split("_", 1)[1]
    if device_name.startswith("PC_"):
        parts = device_name.split("_")
        if len(parts) >= 2:
            return parts[1]
    return None


def _infer_role_from_pc(pc_name: str) -> str | None:
    if not pc_name.startswith("PC_"):
        return None
    parts = pc_name.split("_")
    if len(parts) < 4:
        return None
    # PC_<SITE>_<ROLE>_<NN> (ROLE may contain underscores)
    return "_".join(parts[2:-1])


def generate_topology_svg(lab: Lab) -> str:
    family = str(lab.requirements.get("family", ""))

    routers = sorted([d.name for d in lab.devices if d.type == "router"])
    switches = sorted([d.name for d in lab.devices if d.type == "switch" and d.name != "S_WAN"])
    pcs = sorted([d.name for d in lab.devices if d.type == "pc"])

    sites = sorted({s for s in (_infer_site(n) for n in routers + switches + pcs) if s})

    pcs_by_site: dict[str, list[str]] = {s: [] for s in sites}
    for pc in pcs:
        site = _infer_site(pc)
        if site and site in pcs_by_site:
            pcs_by_site[site].append(pc)

    margin = 40
    title_h = 40
    legend_h = 80
    header_h = 52
    site_top_y = margin + title_h + 20

    # Layout grid (fit within each site column)
    pcs_per_row = 2
    pc_dx = 160
    pc_dy = 72
    role_row_h = 22

    col_w = 360
    sidebar_w = 380

    sidebar_left = margin * 2 + col_w * max(1, len(sites))

    # Precompute per-site PC rows (grouped by role) for sizing
    pc_layout: dict[str, list[tuple[str, list[str]]]] = {}
    max_rows_total = 0
    for s in sites:
        role_map: dict[str, list[str]] = {}
        for pc in pcs_by_site.get(s, []):
            role = _infer_role_from_pc(pc) or "PC"
            role_map.setdefault(role, []).append(pc)
        role_groups = [(role, sorted(pcs)) for role, pcs in sorted(role_map.items(), key=lambda kv: kv[0].casefold())]
        pc_layout[s] = role_groups

        rows_total = 0
        for _, pcs_list in role_groups:
            rows_total += 1  # role label row
            rows_total += int(math.ceil(len(pcs_list) / pcs_per_row)) if pcs_list else 0
        max_rows_total = max(max_rows_total, rows_total)

    width = max(960, sidebar_left + sidebar_w)
    height = margin * 2 + title_h + legend_h + header_h + 240 + max(1, max_rows_total) * pc_dy

    # device -> (x, y, style_key)
    pos: dict[str, tuple[int, int, str]] = {}

    # Optional WAN switch
    if family == "hq_branch_wan" and any(d.name == "S_WAN" for d in lab.devices):
        topo_center_x = margin + (col_w * max(1, len(sites))) // 2
        wan_x = topo_center_x - _STYLES["wan_switch"].w // 2
        wan_y = margin
        pos["S_WAN"] = (wan_x, wan_y, "wan_switch")

    site_index: dict[str, int] = {s: i for i, s in enumerate(sites)}

    role_boxes: list[tuple[int, int, int, int, str]] = []

    def _role_box_color(role: str) -> str:
        key_sum = sum(ord(c) for c in str(role))
        palette = ["#F9FAFB", "#EFF6FF", "#ECFDF5", "#FFF7ED", "#FDF2F8"]
        return palette[key_sum % len(palette)]

    for idx, site in enumerate(sites):
        x0 = margin + idx * col_w

        r_name = f"R_{site}"
        s_name = f"S_{site}"

        # Center router/switch in the site column
        r_style = _STYLES["router"]
        s_style = _STYLES["switch"]
        r_x = x0 + (col_w - r_style.w) // 2
        s_x = x0 + (col_w - s_style.w) // 2

        if r_name in routers:
            pos[r_name] = (r_x, site_top_y, "router")
        if s_name in switches:
            pos[s_name] = (s_x, site_top_y + 100, "switch")

        # PCs under switch
        base_x = x0 + 20
        cursor_y = site_top_y + 200
        for role, pc_list in pc_layout.get(site, []):
            cursor_y += role_row_h
            role_y0 = cursor_y - role_row_h + 2
            for i, pc_name in enumerate(pc_list):
                row = i // pcs_per_row
                col = i % pcs_per_row
                px = base_x + col * pc_dx
                py = cursor_y + row * pc_dy
                pos[pc_name] = (px, py, "pc")

            pc_rows = int(math.ceil(len(pc_list) / pcs_per_row)) if pc_list else 0
            role_h = role_row_h + pc_rows * pc_dy
            role_boxes.append(
                (
                    base_x - 10,
                    role_y0,
                    col_w - 40,
                    max(role_row_h + 4, role_h),
                    _role_box_color(role),
                )
            )
            cursor_y += pc_rows * pc_dy

    # SVG helpers
    def center(name: str) -> tuple[float, float] | None:
        if name not in pos:
            return None
        x, y, style_key = pos[name]
        st = _STYLES[style_key]
        return (x + st.w / 2.0, y + st.h / 2.0)

    def node_rect(name: str) -> str:
        x, y, style_key = pos[name]
        st = _STYLES[style_key]
        label = html.escape(name)
        rx = 10
        return (
            f'<g class="node">'
            f'<rect x="{x}" y="{y}" width="{st.w}" height="{st.h}" rx="{rx}" ry="{rx}" '
            f'fill="{st.fill}" stroke="{st.stroke}" stroke-width="2" />'
            f'<text x="{x + st.w / 2}" y="{y + st.h / 2 + 5}" text-anchor="middle" '
            f'font-family="Segoe UI, Arial" font-size="14" fill="#111827">{label}</text>'
            f'</g>'
        )

    def site_box(site: str, idx: int) -> str:
        x0 = margin + idx * col_w
        y0 = site_top_y - 20
        w = col_w - 10
        h = height - y0 - margin
        label = html.escape(site)
        return (
            f'<g class="site">'
            f'<rect x="{x0 + 5}" y="{y0}" width="{w}" height="{h}" rx="12" ry="12" '
            f'fill="#F9FAFB" stroke="#E5E7EB" stroke-width="2" />'
            f'<text x="{x0 + 18}" y="{y0 + 20}" font-family="Segoe UI, Arial" font-size="14" '
            f'fill="#374151">SITE: {label}</text>'
            f'</g>'
        )

    def role_labels_svg(site: str, idx: int) -> str:
        x0 = margin + idx * col_w
        base_x = x0 + 20
        cursor_y = site_top_y + 200
        out: list[str] = []
        for role, pc_list in pc_layout.get(site, []):
            cursor_y += role_row_h
            safe_role = html.escape(role)
            out.append(
                f'<text x="{base_x}" y="{cursor_y - 6}" font-family="Segoe UI, Arial" font-size="12" '
                f'fill="#4B5563">{safe_role}</text>'
            )
            cursor_y += int(math.ceil(len(pc_list) / pcs_per_row)) * pc_dy
        return "\n".join(out)

    def legend_svg() -> str:
        x0 = sidebar_left
        y0 = margin + 10
        node_items = [
            ("router", "Router"),
            ("switch", "Switch"),
            ("pc", "PC"),
        ]
        if family == "hq_branch_wan":
            node_items.append(("wan_switch", "WAN switch"))

        link_items = ["trunk", "access"]
        if family == "hq_branch_wan":
            link_items.append("wan")

        cable_items = [
            "straight-through",
            "crossover",
            "fiber",
            "serial",
        ]

        box_h = 22 + 18 * len(node_items) + 18 + 18 * len(link_items) + 18 + 18 * len(cable_items)
        out: list[str] = [
            f'<g class="legend">',
            f'<rect x="{x0}" y="{y0}" width="340" height="{box_h}" rx="10" ry="10" '
            f'fill="#FFFFFF" stroke="#E5E7EB" stroke-width="2" />',
            f'<text x="{x0 + 12}" y="{y0 + 18}" font-family="Segoe UI, Arial" font-size="13" fill="#111827">Legend</text>',
        ]
        cy = y0 + 34
        for key, label in node_items:
            st = _STYLES[key]
            out.append(
                f'<rect x="{x0 + 12}" y="{cy - 12}" width="18" height="12" fill="{st.fill}" stroke="{st.stroke}" stroke-width="2" />'
            )
            out.append(
                f'<text x="{x0 + 38}" y="{cy - 2}" font-family="Segoe UI, Arial" font-size="12" fill="#374151">{html.escape(label)}</text>'
            )
            cy += 18

        cy += 8
        out.append(
            f'<text x="{x0 + 12}" y="{cy}" font-family="Segoe UI, Arial" font-size="12" fill="#111827">Links</text>'
        )
        cy += 18
        for link_kind in link_items:
            lst = _LINK_STYLES[link_kind]
            dash = _LINK_DASHARRAY.get(link_kind, "")
            dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
            label = "Trunk" if link_kind == "trunk" else "Access" if link_kind == "access" else "WAN"
            out.append(
                f'<line x1="{x0 + 12}" y1="{cy - 6}" x2="{x0 + 30}" y2="{cy - 6}" stroke="#111827" stroke-width="{lst.stroke_width}"{dash_attr} />'
            )
            out.append(
                f'<text x="{x0 + 38}" y="{cy - 2}" font-family="Segoe UI, Arial" font-size="12" fill="#374151">{html.escape(label)}</text>'
            )
            cy += 18

        cy += 8
        out.append(
            f'<text x="{x0 + 12}" y="{cy}" font-family="Segoe UI, Arial" font-size="12" fill="#111827">Cable types</text>'
        )
        cy += 18
        for cable_key in cable_items:
            stroke = _cable_color(cable_key)
            label = _cable_display_name(cable_key)
            out.append(
                f'<line x1="{x0 + 12}" y1="{cy - 6}" x2="{x0 + 30}" y2="{cy - 6}" stroke="{stroke}" stroke-width="3" />'
            )
            out.append(
                f'<text x="{x0 + 38}" y="{cy - 2}" font-family="Segoe UI, Arial" font-size="12" fill="#374151">{html.escape(label)}</text>'
            )
            cy += 18
        out.append("</g>")
        return "\n".join(out)

    def cabling_panel_svg() -> str:
        x0 = sidebar_left
        y0 = margin + 10 + 170

        def _fa_port_num(port: str) -> int | None:
            m = re.fullmatch(r"Fa0/(\d+)", str(port).strip())
            if not m:
                return None
            try:
                return int(m.group(1))
            except ValueError:
                return None

        trunk_wan_lines: list[str] = []
        access_by_switch: dict[str, list[tuple[int, str]]] = {}

        for l in lab.links:
            ct = getattr(l, "cable_type", "straight-through")
            cable_name = _cable_display_name(ct)

            if l.a_device == "S_WAN" or l.b_device == "S_WAN":
                trunk_wan_lines.append(
                    f"{l.a_device}:{l.a_port} <-> {l.b_device}:{l.b_port} ({cable_name})"
                )
                continue

            if l.a_device.startswith("PC_") or l.b_device.startswith("PC_"):
                sw = None
                sw_port = None
                if l.a_device.startswith("S_"):
                    sw = l.a_device
                    sw_port = l.a_port
                elif l.b_device.startswith("S_"):
                    sw = l.b_device
                    sw_port = l.b_port

                pn = _fa_port_num(str(sw_port)) if sw_port else None
                if sw and pn is not None:
                    access_by_switch.setdefault(sw, []).append((pn, cable_name))
                continue

            trunk_wan_lines.append(
                f"{l.a_device}:{l.a_port} <-> {l.b_device}:{l.b_port} ({cable_name})"
            )

        access_lines: list[str] = []
        for sw, ports_and_cables in sorted(access_by_switch.items(), key=lambda kv: kv[0].casefold()):
            ports = sorted({p for p, _ in ports_and_cables})
            cables = sorted({c for _, c in ports_and_cables}, key=lambda s: s.casefold())
            if not ports:
                continue
            min_p = ports[0]
            max_p = ports[-1]
            count = len(ports)
            cable_desc = cables[0] if len(cables) == 1 else "Mixed"
            if min_p == max_p:
                access_lines.append(f"{sw}: Fa0/{min_p} -> {count} PC(s) ({cable_desc})")
            else:
                access_lines.append(f"{sw}: Fa0/{min_p}..Fa0/{max_p} -> {count} PC(s) ({cable_desc})")

        lines: list[str] = []
        if trunk_wan_lines:
            lines.append("[Trunk/WAN]")
            lines.extend(sorted(trunk_wan_lines, key=lambda s: s.casefold()))
        if access_lines:
            if lines:
                lines.append("---")
            lines.append("[Access]")
            lines.extend(access_lines)

        max_lines = 32
        shown = lines[:max_lines]
        if len(lines) > max_lines:
            shown.append(f"... ({len(lines) - max_lines} more)")

        box_h = 28 + 14 * len(shown)
        out: list[str] = [
            f'<g class="cabling">',
            f'<rect x="{x0}" y="{y0}" width="340" height="{box_h}" rx="10" ry="10" fill="#FFFFFF" stroke="#E5E7EB" stroke-width="2" />',
            f'<text x="{x0 + 12}" y="{y0 + 18}" font-family="Segoe UI, Arial" font-size="13" fill="#111827">Cabling summary</text>',
        ]

        cy = y0 + 36
        for s in shown:
            safe = html.escape(s)
            out.append(
                f'<text x="{x0 + 12}" y="{cy}" font-family="Consolas, Courier New" font-size="10" fill="#374151">{safe}</text>'
            )
            cy += 14
        out.append("</g>")
        return "\n".join(out)

    def role_boxes_svg() -> str:
        out: list[str] = []
        for x, y, w, h, fill in role_boxes:
            out.append(
                f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" ry="10" fill="{fill}" stroke="#E5E7EB" stroke-width="1" />'
            )
        return "\n".join(out)

    # Draw
    link_elems: list[str] = []
    wan_bus_y = margin + title_h + 5
    for l in lab.links:
        ca = center(l.a_device)
        cb = center(l.b_device)
        if not ca or not cb:
            continue

        x1, y1 = ca
        x2, y2 = cb
        if l.a_device == "S_WAN" or l.b_device == "S_WAN":
            link_kind = "wan"
        elif l.a_device.startswith("PC_") or l.b_device.startswith("PC_"):
            link_kind = "access"
        else:
            link_kind = "trunk"

        lst = _LINK_STYLES[link_kind]
        dash = _LINK_DASHARRAY.get(link_kind, "")
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        ct = getattr(l, "cable_type", "straight-through")
        cable_stroke = _cable_color(ct)

        if link_kind == "access":
            opacity = "0.35"
            stroke_w = 1
            link_elems.append(
                f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                f'stroke="{cable_stroke}" stroke-width="{stroke_w}" stroke-opacity="{opacity}" stroke-linecap="round" />'
            )
        elif link_kind == "wan":
            # Route WAN links orthogonally via a shared bus line near the top to avoid criss-crossing diagonals.
            router_site = _infer_site(l.a_device) if l.a_device.startswith("R_") else _infer_site(l.b_device)
            si = site_index.get(str(router_site), 0)
            bus_y = wan_bus_y - si * 6
            path = f"M {x1:.1f} {y1:.1f} L {x1:.1f} {bus_y:.1f} L {x2:.1f} {bus_y:.1f} L {x2:.1f} {y2:.1f}"
            link_elems.append(
                f'<path d="{path}" fill="none" stroke="{cable_stroke}" stroke-width="{lst.stroke_width}" stroke-linecap="round"{dash_attr} />'
            )
        else:
            link_elems.append(
                f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                f'stroke="{cable_stroke}" stroke-width="{lst.stroke_width}" stroke-linecap="round"{dash_attr} />'
            )

        label = ""
        if link_kind != "access":
            label = f"{l.a_port} <-> {l.b_port} [{_cable_short_name(ct)}]".strip()
        if label:
            dx = x2 - x1
            dy = y2 - y1
            length = math.hypot(dx, dy)
            if length <= 1e-6:
                continue

            # Bias label position toward PC endpoint (spreads labels when many PCs connect to one switch).
            a_is_pc = l.a_device.startswith("PC_")
            b_is_pc = l.b_device.startswith("PC_")
            if a_is_pc and not b_is_pc:
                mx = x1 * 0.65 + x2 * 0.35
                my = y1 * 0.65 + y2 * 0.35
            elif b_is_pc and not a_is_pc:
                mx = x2 * 0.65 + x1 * 0.35
                my = y2 * 0.65 + y1 * 0.35
            else:
                mx = (x1 + x2) / 2.0
                my = (y1 + y2) / 2.0

            # Perpendicular offset so labels don't sit exactly on the line.
            key_sum = sum(ord(c) for c in f"{l.a_device}:{l.a_port}-{l.b_device}:{l.b_port}")
            sign = 1.0 if (key_sum % 2 == 0) else -1.0
            ox = (-dy / length) * 12.0 * sign
            oy = (dx / length) * 12.0 * sign

            lx = mx + ox
            ly = my + oy

            safe_label = html.escape(label)

            approx_w = max(36, int(len(label) * 6.5))
            approx_h = 16
            rx = 4
            link_elems.append(
                f'<rect x="{lx - approx_w / 2:.1f}" y="{ly - approx_h + 4:.1f}" '
                f'width="{approx_w}" height="{approx_h}" rx="{rx}" ry="{rx}" '
                f'fill="#FFFFFF" opacity="0.85" />'
            )
            link_elems.append(
                f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle" '
                f'font-family="Segoe UI, Arial" font-size="10" fill="#111827">{safe_label}</text>'
            )

    nodes_svg = "\n".join(node_rect(n) for n in sorted(pos.keys()))
    lines_svg = "\n".join(link_elems)
    sites_svg = "\n".join(site_box(site, idx) for idx, site in enumerate(sites))
    role_boxes_layer = role_boxes_svg()
    roles_svg = "\n".join(role_labels_svg(site, idx) for idx, site in enumerate(sites))
    legend = legend_svg()
    cabling_panel = cabling_panel_svg()

    title = html.escape(str(lab.checklist.get("meta", {}).get("lab_name", "Lab")))

    return (
        "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
        f"<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"{width}\" height=\"{height}\" viewBox=\"0 0 {width} {height}\">\n"
        f"<rect x=\"0\" y=\"0\" width=\"{width}\" height=\"{height}\" fill=\"#FFFFFF\" />\n"
        f"<text x=\"{margin}\" y=\"{margin + 10}\" font-family=\"Segoe UI, Arial\" font-size=\"18\" fill=\"#111827\">{title}</text>\n"
        f"{legend}\n"
        f"{cabling_panel}\n"
        f"<g class=\"sites\">\n{sites_svg}\n</g>\n"
        f"<g class=\"role_boxes\">\n{role_boxes_layer}\n</g>\n"
        f"<g class=\"links\">\n{lines_svg}\n</g>\n"
        f"<g class=\"roles\">\n{roles_svg}\n</g>\n"
        f"<g class=\"nodes\">\n{nodes_svg}\n</g>\n"
        "</svg>\n"
    )
