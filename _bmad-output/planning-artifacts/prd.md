# Product Requirements Document (PRD)

## 1. Overview

### 1.1 Product name
Packet Tracer Lab Generator (desktop, offline)

### 1.2 Summary
An offline desktop application that generates Cisco Packet Tracer-compatible labs from user constraints. The app produces:

- A complete **lab bundle** (diagram, cabling plan, IP/VLAN plans, per-device configs, validation assets)
- A **Cisco Packet Tracer project file (`.pkt`)** that opens in Packet Tracer with the topology prebuilt (v0 target)

The primary audience is **students/self-learners** who need guided, reproducible labs covering:

- VLANs + trunking
- Inter-VLAN routing (router-on-a-stick)
- DHCP
- OSPF (for multi-site scenarios)

### 1.3 Primary user
Student / self-learner (beginner → early intermediate)

### 1.4 Platforms
- Windows desktop (v0)

### 1.5 Guiding principles
- Offline-first (no external services required)
- Deterministic generation (seeded; reproducible outputs)
- Human-first learning experience (bundle teaches + debugs common mistakes)
- Compiler-like correctness (block export on preflight failures)

---

## 2. Problem statement
Students learning networking struggle to create correct Packet Tracer labs that include VLANs, trunking, router-on-a-stick, DHCP, and (optionally) multi-site routing. Common failure modes include wrong cabling, incorrect VLAN assignment, missing trunk VLANs, interfaces left shut, and routing neighbors not forming.

The product should generate labs that are:

- Unambiguous to build
- Easy to validate
- Repeatable and scalable (many labs with consistent structure)

---

## 3. Goals / Non-goals

### 3.1 Goals (v0)
- Generate a network lab from user input (guided form; optional prompt-assisted draft)
- Export:
  - **Lab bundle folder** containing all documentation, plans, configs, and validation artifacts
  - **`.pkt` file** that loads in Cisco Packet Tracer with the lab topology already constructed
- Support two generator families:
  - `small_office`
  - `hq_branch_wan` (HQ + 1–5 branches)
- Support:
  - VLANs, trunking, router-on-a-stick
  - DHCP per VLAN per site
  - OSPF across sites (area 0 only)
- Provide a one-click **Validation Checklist view** in-app that guides the student through verification steps
- Fail-fast preflight validation (block export on invalid designs)

### 3.2 Non-goals (v0)
- Full network simulation inside the app (Packet Tracer is the execution environment)
- Advanced enterprise features (NAT, ACLs, STP tuning, multi-area OSPF, BGP, IPv6)
- Cloud sync or online accounts
- Auto-grading / instructor dashboards

---

## 4. Personas & use cases

### 4.1 Personas
- **Student Sam**: Wants a clear lab with steps, configs, and a checklist to confirm success.

### 4.2 Top use cases
- **UC1: Generate a small office VLAN lab**
  - Student chooses roles/departments (e.g., Staff/IT/Guest), PC counts, seed
  - Exports lab bundle + `.pkt`
  - Follows docs or uses `.pkt` directly, then validates

- **UC2: Generate HQ + branch lab with OSPF**
  - Student sets number of branches, roles per site, seed
  - Exports lab bundle + `.pkt`
  - Uses checklist to validate OSPF neighbors, routes, and pings

---

## 5. Scope (v0) — Functional requirements

### 5.1 Inputs
- **Network family**: `small_office` or `hq_branch_wan`
- **Site count**:
  - `small_office`: 1
  - `hq_branch_wan`: HQ + 1–5 branches
- **Roles/Departments per site** (mapped to VLANs)
- **PC counts per role** (defaults allowed)
- **Determinism seed** (integer)

### 5.2 Device model set (v0)
- Routers: Cisco 1941
- Switches: Cisco 2960
- PCs: PC-PT

### 5.3 Naming conventions (v0)
- Routers: `R_<SITE>` (e.g., `R_HQ`, `R_BR1`)
- Switches: `S_<SITE>` plus optional `S_WAN` for WAN fanout
- PCs: `PC_<SITE>_<ROLE>_<NN>`

### 5.4 Addressing plan (v0 default)
- Per-site/per-VLAN subnets: `10.<site_idx>.<vlan_id>.0/24`, gateway `.1`
- WAN subnet (when applicable): `10.254.0.0/24`

### 5.5 L2/L3 behavior (v0)
- VLANs:
  - Fixed sequence `10, 20, 30, ...` (up to 9 roles)
- Trunking:
  - One or more trunks per site as required by topology
  - Allowed VLAN completeness enforced
- Inter-VLAN routing:
  - Router-on-a-stick on the site router (subinterfaces)
- DHCP:
  - DHCP pools on the site router per VLAN
- Routing:
  - OSPF process id 1, area 0 only
  - Advertise WAN + all site VLAN subnets

### 5.6 Exports (must)

#### 5.6.1 Lab bundle folder export
Export a folder (“lab bundle”) containing at minimum:

- Topology representations:
  - `topology/nodes.csv`
  - `topology/links.csv`
  - `topology/diagram.svg` (includes link port labels)
- Plans:
  - `addressing/ip-plan.csv`
  - `addressing/vlan-plan.csv`
  - `addressing/trunk-plan.csv`
  - `addressing/role-vlan-mapping.csv`
- Configs:
  - `configs/final/*.txt`
  - `configs/checkpoints/*/*.txt`
- Validation:
  - `validation/checklist.json`
  - `validation/ping-matrix.csv`
  - `validation/expected-outputs/*`
  - `validation/preflight-report.json`
- Docs:
  - `docs/START-HERE.txt`
  - `docs/TROUBLESHOOTING.txt`
- Packaging:
  - `manifest.json` (sha256 + size per file)

#### 5.6.2 `.pkt` generation export (v0 target)
- The app must export a Packet Tracer project file (`.pkt`) that:
  - Opens in Cisco Packet Tracer
  - Contains the generated devices and physical links
  - Preserves device names matching the bundle

Notes:
- If `.pkt` generation is not reliably achievable for the target Packet Tracer versions, the product must:
  - Clearly surface the limitation (version compatibility warning)
  - Provide a seamless fallback to “bundle-only” workflow without blocking students

### 5.7 In-app Validation Checklist (must)
- Provide an in-app “Validation” view that reads exported validation assets and presents a checklist with:
  - Title
  - Why it matters
  - Where to run (device)
  - Commands to run
  - Expected patterns
  - Common failures
  - Next steps

### 5.8 Preflight validation (must)
Block export if any of these checks fail:

- **Identity-locking WAN switch mapping** (if `hq_branch_wan` with `S_WAN`)
- **Allowed-VLAN completeness** (all access VLANs must be allowed on trunk)
- **OSPF completeness** (all required networks advertised; router-ids unique)
- No overlapping subnets
- No duplicate IP assignments
- Every required interface explicitly `no shutdown`

---

## 6. UX requirements (v0)

### 6.1 Primary screens
- **New Lab / Configure**
  - Choose family, branches, roles, PC counts, seed
- **Preview**
  - Show topology diagram + summarized plans (VLAN/IP/trunks)
- **Export**
  - Choose output folder
  - Export bundle + `.pkt`
  - Surface preflight results clearly (block export on failure)
- **Validation**
  - Show checklist driven by `validation/checklist.json`
  - Copy-to-clipboard for commands

### 6.2 UX quality bar
- Student-friendly language
- Clear “what to do next” (START-HERE prominence)
- Minimal configuration required to get a working lab (sane defaults)

---

## 7. Non-functional requirements
- **Offline**: No network required
- **Determinism**: Same input + seed produces identical outputs
- **Performance**: Export completes within a reasonable time for ~100 devices (target: < 10s on typical student laptop; track and revisit)
- **Portability**: Single-folder export; no hidden dependencies
- **Reliability**: Preflight blocks invalid exports; errors are actionable

---

## 8. Metrics (v0)
- Time-to-first-successful-ping for a student using the bundle
- Export success rate (no preflight failures in default presets)
- Number of “common mistakes” avoided (qualitative feedback)

---

## 9. Risks & mitigations
- **Risk: `.pkt` format/compatibility**
  - Mitigation:
    - Define supported Packet Tracer versions explicitly
    - Implement automated sanity checks on produced `.pkt` where possible
    - Provide bundle-only fallback path

- **Risk: Student overwhelm**
  - Mitigation:
    - Provide presets (small office; HQ+1 branch)
    - Keep advanced knobs hidden under “Advanced”

---

## 10. Acceptance criteria (v0)
- User can generate both families (`small_office`, `hq_branch_wan`) with default presets
- Export produces lab bundle with the required artifact set
- Export produces `.pkt` that opens in Packet Tracer and matches the generated topology
- Device configs enable:
  - Inter-VLAN pings within a site
  - DHCP lease acquisition per VLAN
  - For multi-site: OSPF neighbors form and routes propagate
- Preflight blocks at least these classes of errors:
  - Missing trunk VLANs
  - Missing OSPF advertisements
  - Duplicate/overlapping addressing
- Validation view renders checklist and is usable end-to-end

---

## 11. Open questions
- Which Packet Tracer versions must be supported for `.pkt` generation in v0?
- Is `.pkt` generation required for both families in v0, or only `small_office` initially?
- Do we need a `lab.json` canonical machine-readable spec in the bundle (in addition to CSVs)?
