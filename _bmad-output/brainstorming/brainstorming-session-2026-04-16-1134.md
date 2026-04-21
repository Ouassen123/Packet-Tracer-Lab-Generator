---
stepsCompleted: [1, 2]
inputDocuments: []
session_topic: 'Offline desktop app that generates Cisco Packet Tracer-compatible network topologies and configurations'
session_goals: 'Define an export workflow (lab bundle) for Packet Tracer: topology/cabling plan, IP plan, and per-device configs; educational/manual build in Packet Tracer is acceptable; scope includes VLANs + trunking + inter-VLAN routing.'
selected_approach: 'ai-recommended'
techniques_used: ['Question Storming', 'Morphological Analysis', 'Reverse Brainstorming']
ideas_generated: ['Question Set: Export Contract (Packet Tracer Lab Bundle)', 'Morphology: Bundle Spec Choices (A2 B3 C3 D1 E2 F3 G2 H3)', 'Bundle Blueprints: MVP/Guided/Classroom-ready', 'Generator Contract: Hybrid Input -> Deterministic Network Generation (v0 requirements)', 'Reverse Brainstorming: Failure Modes -> Safeguards (Packet Tracer labs)', 'v0 Safeguards Selected (A/C/D) + One-Click Validation Checklist View', 'Validation Checklist Spec: checklist.json schema + Preflight rules (A/C/D)']
context_file: ''
---

# Implementation notes (current)

- **Generator families**: `small_office`, `hq_branch_wan`
- **Device models (v0)**: Router `Cisco 1941`, Switch `Cisco 2960`, PC `PC-PT`
- **Naming convention (current)**:
  - Routers: `R_<SITE>` (e.g. `R_SO`, `R_HQ`, `R_BR1`)
  - Switches: `S_<SITE>` (e.g. `S_SO`, `S_HQ`, `S_BR1`) + WAN fanout switch `S_WAN` (for `hq_branch_wan`)
  - PCs: `PC_<SITE>_<ROLE>_<NN>` (e.g. `PC_SO_Staff_01`)
- **VLAN IDs**: fixed sequence `10,20,30,...` (max 9 roles in v0)
- **Addressing (current)**:
  - Per-site/per-VLAN subnets: `10.<site_idx>.<vlan_id>.0/24` with gateway `.1`
  - WAN subnet (if applicable): `10.254.0.0/24`
- **Bundle artifacts (implemented)**:
  - `topology/nodes.csv`, `topology/links.csv`, `topology/diagram.svg` (SVG diagram includes link port labels)
  - `addressing/ip-plan.csv`, `addressing/vlan-plan.csv`, `addressing/trunk-plan.csv`, `addressing/role-vlan-mapping.csv`
  - `configs/final/*.txt` + `configs/checkpoints/*/*.txt`
  - `validation/checklist.json`, `validation/ping-matrix.csv`, `validation/expected-outputs/*`, `validation/preflight-report.json`
  - `docs/START-HERE.txt`, `docs/TROUBLESHOOTING.txt`
  - `manifest.json` (sha256 + size for all files in bundle)
- **Desktop app (current)**:
  - PyQt6 UI (`python -m ptgui`) with Preview/Export + Manifest view + open buttons for docs/diagram
  - Standalone EXE via PyInstaller: `dist/PacketTracerLabGenerator/PacketTracerLabGenerator.exe`

# Brainstorming Session Results

**Facilitator:** rida
**Date:** 2026-04-16
## Session Overview

**Topic:** Offline desktop app that generates Cisco Packet Tracer-compatible network topologies and configurations
**Goals:** Define an export workflow (lab bundle) for Packet Tracer: topology/cabling plan, IP plan, and per-device configs; educational/manual build in Packet Tracer is acceptable; scope includes VLANs + trunking + inter-VLAN routing.

### Session Setup

**Export UX target (Q1):** Lab bundle folder export
**Manual work in Packet Tracer (Q2):** Acceptable / educational
**Device scope (Q3):** VLANs + trunking + inter-VLAN routing

## Technique Selection

**Approach:** AI-Recommended Techniques
**Analysis Context:** Offline desktop app that generates Cisco Packet Tracer-compatible network topologies and configurations with focus on defining a lab-bundle export workflow for Packet Tracer.

**Recommended Techniques:**

- **Question Storming:** Define the export “contract” by generating the questions that the bundle must answer (what’s exported, what the student does in Packet Tracer, what success looks like).
- **Morphological Analysis:** Systematically enumerate bundle artifacts (diagram, cabling, addressing, configs, verification, teaching notes) and possible formats/levels to select an MVP bundle spec.
- **Reverse Brainstorming:** Identify how students could fail even with the bundle, then invert failures into bundle improvements (validation hints, troubleshooting checklist, expected tests).

**AI Rationale:** The export workflow is a multi-part system with many hidden assumptions and failure modes. This sequence first clarifies requirements (questions), then explores the design space comprehensively (morphology), then hardens it for real student use (reverse brainstorming).

## Technique Execution Results

### Question Storming

**Focus:** Define the export “contract” for a beginner-friendly lab-bundle workflow.

**Learner level:** Beginner (guided but educational)
**Inter-VLAN method:** Router-on-a-stick

#### Top 3 Critical Export-Contract Questions

1. What exact steps must a student follow in Cisco Packet Tracer to recreate the topology from start to first successful ping between VLANs?
2. How will the bundle specify cabling connections (ports, device-to-device links) in a way that eliminates ambiguity?
3. What validation steps (ping tests, expected outputs) must be included to confirm the network is correctly configured?

#### Full Question Set (Export Contract)

1. What exact steps must a student follow in Cisco Packet Tracer to recreate the topology from start to first successful ping between VLANs?
2. How will the bundle clearly define device selection (router, switch models) to avoid incompatibility issues in Packet Tracer?
3. How will the bundle specify cabling connections (ports, device-to-device links) in a way that eliminates ambiguity?
4. How will VLAN configuration be defined (VLAN IDs, names, access ports, trunk ports, inter-VLAN routing method)?
5. What validation steps (ping tests, expected outputs) must be included to confirm the network is correctly configured?
6. How will the bundle clearly indicate which commands belong to routers versus switches to avoid misconfiguration?
7. How will we handle interface shutdown states (ensuring all required interfaces are activated with "no shutdown")?
8. How will the bundle guide students in verifying trunk configuration correctness (allowed VLANs, trunk mode, native VLAN)?
9. How will we ensure default gateway configuration is correctly applied on all PCs within each VLAN?
10. How will we provide troubleshooting guidance if connectivity tests (ping) fail between VLANs?
11. What is the first screen/page the student reads after unzipping the bundle, and what must it contain?
12. What are the top 3 mistakes beginners make in Packet Tracer for this lab (wrong cable type, wrong port, wrong VLAN), and how will the bundle preempt them?
13. How do we make the steps guided but educational (explain why each step exists, not just what to click/type)?
14. What should the bundle do if the student’s Packet Tracer version/device list differs (fallback devices or “equivalent models” list)?
15. What is the minimal representation of topology that is unambiguous: diagram image, table, or both?
16. Do we want to standardize node naming (e.g., R1, S1, PC10) and enforce it in all artifacts?
17. How will we encode interface naming differences (G0/0 vs F0/0) across models?
18. How do we specify physical placement/layout, or do we explicitly say “layout doesn’t matter”?
19. Do we require specific ports (e.g., S1 Fa0/1) or allow “any access port” as long as it’s consistent?
20. How will we specify cable types (straight-through/crossover) for beginners, or rely on Packet Tracer auto-correct?
21. How will we handle multi-switch trunking (if present): how many trunks, which ports, allowed VLAN list?
22. Do we export final configs only, or also checkpoint configs (Step 1/2/3 snapshots) to teach incrementally?
23. Will the bundle include copy/paste-ready CLI blocks per device, or line-by-line instruction with explanation?
24. How do we indicate where commands must be run (router vs switch) so beginners don’t paste in the wrong place?
25. What exact expected outputs do we include (e.g., show vlan brief, show interfaces trunk, show ip interface brief, ping matrix)?

### Morphological Analysis

**Goal:** Convert the export contract into a concrete lab-bundle specification by selecting one option per bundle dimension.

**Selections:** A2 B3 C3 D1 E2 F3 G2 H3

**Default lab size:** 3 VLANs, 2 PCs per VLAN

**Interpretation of selected options:**

- **A2:** Human-first docs + machine-readable `lab.json`
- **B3:** Topology diagram + CSV + JSON representations
- **C3:** Exact cabling/ports table + beginner “common mistakes” callouts
- **D1:** Per-VLAN `/24` using a fixed addressing pattern
- **E2:** 3–4 VLANs + single trunk (teaching sweet spot)
- **F3:** Router-on-a-stick explained + copy/paste-ready CLI blocks
- **G2:** Checkpoint configs (Step 1/2/3) + final configs
- **H3:** Validation + troubleshooting + expected outputs blocks (text/screenshot equivalents)

#### Concrete Bundle Defaults (for initial implementation)

- **Naming convention:** `R1`, `S1`, `PC10/PC11` (VLAN 10), `PC20/PC21` (VLAN 20), `PC30/PC31` (VLAN 30)
- **VLANs:** 10, 20, 30
- **Addressing pattern (D1):**
  - VLAN 10: `192.168.10.0/24`, gateway `192.168.10.1`
  - VLAN 20: `192.168.20.0/24`, gateway `192.168.20.1`
  - VLAN 30: `192.168.30.0/24`, gateway `192.168.30.1`
- **Trunk:** `S1` to `R1` (router-on-a-stick)

#### Bundle Blueprints (3 variants)

**[Category #1]**: MVP Lab Bundle
_Concept_: Minimal but unambiguous bundle: one `lab.json`, one diagram, one cabling table, one IP/VLAN plan, and final configs + basic validation. Optimized for quick export and quick student success.
_Novelty_: Keeps machine-readability from day one (`lab.json`) while staying beginner-friendly with a short guided path.

```text
lab-bundle/
  README.md
  lab.json
  topology.png
  topology/
    nodes.csv
    links.csv
  cabling/
    cabling.csv
    common-mistakes.md
  addressing/
    ip-plan.csv
    vlan-plan.csv
  configs/
    final/
      R1.txt
      S1.txt
  validation/
    validation.md
    ping-matrix.csv
```

**[Category #2]**: Guided (Beginner) Lab Bundle
_Concept_: Adds step-by-step build instructions + checkpoint configs aligned to teaching milestones (place devices, cable, VLANs, trunk, router subinterfaces, PC IPs). Includes expected `show` outputs blocks for self-checking.
_Novelty_: Turns export into a “mini-course” where the bundle itself teaches and debugs common Packet Tracer mistakes.

```text
lab-bundle/
  README.md
  lab.json
  topology.png
  docs/
    getting-started.md
    step-01-place-devices.md
    step-02-cabling.md
    step-03-vlans-access-ports.md
    step-04-trunking.md
    step-05-router-on-a-stick.md
    step-06-pc-ip-default-gw.md
    step-07-validation.md
  topology/
    nodes.csv
    links.csv
    topology.json
  cabling/
    cabling.csv
    port-map.md
    common-mistakes.md
  addressing/
    ip-plan.csv
    vlan-plan.csv
    interface-ip-map.csv
  configs/
    checkpoints/
      step-03/
        S1.txt
      step-04/
        S1.txt
      step-05/
        R1.txt
        S1.txt
      final/
        R1.txt
        S1.txt
  validation/
    validation.md
    ping-matrix.csv
    expected-outputs/
      R1_show-ip-interface-brief.txt
      R1_show-running-config_excerpt.txt
      S1_show-vlan-brief.txt
      S1_show-interfaces-trunk.txt
  troubleshooting/
    if-ping-fails.md
```

**[Category #3]**: Classroom-Ready Lab Bundle
_Concept_: Adds instructor artifacts (answer key + rubric), alternative difficulty variants, and more structured troubleshooting. Designed for repeatability across cohorts.
_Novelty_: Enables scalable teaching: same generator can produce many labs with consistent structure, grading hooks, and difficulty tiers.

```text
lab-bundle/
  README.md
  lab.json
  topology.png
  docs/
    student-guide.md
    quick-reference.md
  topology/
    nodes.csv
    links.csv
    topology.json
  cabling/
    cabling.csv
    common-mistakes.md
  addressing/
    ip-plan.csv
    vlan-plan.csv
    interface-ip-map.csv
  configs/
    checkpoints/
      ...
    final/
      R1.txt
      S1.txt
  validation/
    validation.md
    ping-matrix.csv
    expected-outputs/
      ...
  troubleshooting/
    if-ping-fails.md
    decision-tree.md
  instructor/
    answer-key.md
    grading-rubric.md
    common-student-errors.md
  variants/
    easy/
      lab.json
    standard/
      lab.json
    challenge/
      lab.json
```

## Generator Contract (Hybrid Input -> Deterministic Generation)

**Clarification:** The bundle blueprints above describe export packaging, but the product goal is to generate arbitrary networks based on user input (not a fixed topology).

**Input style:** Hybrid (Natural-language prompt produces a draft constraint set, then user edits in a form)

**Supported network families (v0):**

- Branch + HQ (WAN)
- Small office

**Features (v0):** VLAN + router-on-a-stick + DHCP + OSPF

**Scale (v0):** ~100 devices

**Determinism:** Generation must be deterministic, with a `seed` used for reproducible tie-breaking.

**Additional v0 knobs:**

- **Branches:** 1 to 5
- **WAN link type:** Gigabit (logical; no serial requirement)
- **OSPF area design:** `area0_only`
- **DHCP location:** Local per site (site router)
- **Device model strictness:** Fixed set of Packet Tracer-supported models
 - **WAN subnet style:** Single shared WAN subnet `10.254.0.0/24`
 - **VLAN membership input:** User describes departments/roles; generator maps roles to VLANs

**Fixed model set (v0):**

- **Routers:** Cisco 1941
- **WAN fanout:** Cisco 2960 used as a "WAN switch" to connect HQ + branch routers logically via gigabit links

**Packet Tracer role:** Packet Tracer is only the execution environment/target for exported labs. The system is a deterministic network generation engine producing complete labs (topology, VLAN, IP plan, Cisco configs) from user constraints.

### Reverse Brainstorming

**Goal:** Enumerate realistic student failure modes when reproducing the lab in Packet Tracer, then invert them into safeguards (export artifacts, validation, troubleshooting, and generator preflight checks).

**User-provided failure modes (seed set):**

1. Wrong cabling between router and switch (trunk ports not used or wrong port connected).
2. VLANs misapplied on access ports (PC in the wrong VLAN or no VLAN assigned).
3. DHCP fails because default gateway or pool is misconfigured on a site.
4. OSPF neighbors never come up because WAN interface is down or network not advertised.
5. Confusion between roles and VLANs (e.g., Sales and HR swapped; wrong mapping on a branch site).

#### Inverted Safeguards (Design Requirements)

**[Category #1]**: Cabling Canon
_Concept_: Export a single source of truth cabling table with exact endpoints and ports, plus a "common mistakes" sheet that calls out the trunk link explicitly and shows the port LEDs/expected interface status.
_Novelty_: Treats cabling as a first-class artifact with verification, not a footnote.

**[Category #2]**: Trunk Truth Table
_Concept_: Export `vlan-plan.csv` and `trunk-plan.csv` (or a combined table) that lists every access port + VLAN and the trunk port + allowed VLAN list, sorted deterministically.
_Novelty_: Makes the VLAN/trunk intent auditable without reading configs.

**[Category #3]**: Role→VLAN “Receipt”
_Concept_: Export `role-vlan-mapping.csv` and repeat the mapping header on every relevant doc page (steps, IP plan, validation). Add a site column so branches cannot silently diverge.
_Novelty_: Reduces semantic confusion by making mapping omnipresent and cross-referenced.

**[Category #4]**: DHCP Sanity Pack
_Concept_: Export `dhcp-plan.csv` per site/VLAN (excluded ranges, pool ranges, gateway, DNS) and include an "expected" snippet (`show ip dhcp binding`, `show ip dhcp pool`) in `expected-outputs/`.
_Novelty_: Moves DHCP from "magic" to a teachable, checkable contract.

**[Category #5]**: OSPF Neighbor Checklist
_Concept_: Include an OSPF checklist section: interface up/up on WAN, matching subnet, `show ip ospf neighbor` expected state, and `show ip route ospf` expected routes.
_Novelty_: Turns routing failures into a guided diagnostic path.

**[Category #6]**: Interface “No-Shut Guarantee”
_Concept_: Generator emits configs that explicitly `no shutdown` every used interface/subinterface and exports a quick `show ip interface brief` expected output.
_Novelty_: Prevents the most common invisible failure: interfaces staying administratively down.

**[Category #7]**: Preflight Validator (Offline)
_Concept_: Before exporting, run a deterministic preflight check that fails the export if any of these are detected: duplicate VLAN IDs with different names, overlapping subnets, duplicate IP assignments, missing trunk VLANs, missing OSPF network statements, DHCP pools not matching gateways.
_Novelty_: Converts runtime student pain into early, actionable generator errors.

**[Category #8]**: Packet Tracer Model Guardrails
_Concept_: Export a `models.md` listing the fixed device models and an "equivalent devices" warning policy (forbid using non-listed models). Add a visible note if a user attempts to change models.
_Novelty_: Treats PT compatibility as an enforced constraint, not advice.

**[Category #9]**: WAN Switch Clarity
_Concept_: If using `S_WAN` as a fanout switch, export a dedicated WAN diagram inset + a WAN port map (Fa0/1=HQ, Fa0/2=BR1...). Include an expected `show interfaces status` snippet for S_WAN.
_Novelty_: Makes the "logical WAN" concrete and debuggable.

**[Category #10]**: Validation as a Scoreboard
_Concept_: Export `ping-matrix.csv` + `validation.md` that specifies exactly which endpoints to test (per VLAN, cross-VLAN, cross-site) and what success looks like. Optional: include a checklist the student can tick.
_Novelty_: Gives students a deterministic finish line and reduces “it doesn’t work” ambiguity.

**[Category #11]**: Troubleshooting Decision Tree
_Concept_: Export `decision-tree.md` with branching checks: (1) cabling, (2) VLAN/access port, (3) trunk, (4) gateways/DHCP, (5) OSPF neighbors, (6) routing table. Each node includes the command to run and the expected key line.
_Novelty_: Compresses instructor knowledge into a repeatable self-service path.

**[Category #12]**: Checkpoint Config Snapshots
_Concept_: Export checkpoint configs aligned to steps (e.g., after VLAN setup, after trunk, after router subinterfaces, after OSPF). Students can compare or recover without starting over.
_Novelty_: Makes the lab resilient to mistakes while still educational.

#### v0 Safeguards Selected

- **A (Identity-locking WAN switch):** Provide an explicit WAN port map and stable branch identity labels so BR1/BR2 cannot be accidentally swapped.
- **C (Allowed-VLAN completeness check):** Preflight + validation ensure every VLAN used in access ports is present on the trunk allowed list.
- **D (OSPF completeness check):** Preflight + validation ensure all required networks are advertised and neighbors/routes appear as expected.

#### One-Click Validation Checklist View (App Feature)

**Goal:** Provide a one-click, in-app checklist generated from validation outputs (ping matrix + OSPF + VLAN + trunk checks). This is not a simulator; it is a guided verification UI that mirrors what students should verify in Packet Tracer.

**Inputs:**

- `validation/ping-matrix.csv`
- `validation/validation.md`
- `validation/expected-outputs/*`
- Exported plans: `role-vlan-mapping.csv`, `vlan-plan.csv`, `trunk-plan.csv` (or equivalent)

**Checklist sections (v0):**

1. **Identity & cabling** (includes WAN port map for `S_WAN`, trunk link for each site)
2. **VLAN & trunk correctness** (allowed VLAN list includes all role VLANs)
3. **DHCP sanity** (PCs get an IP in the right subnet, gateway = `.1`)
4. **OSPF neighbors** (expected neighbor count per router) + **OSPF routes** (remote VLAN routes present)
5. **Ping scoreboard** (matrix view: per VLAN, cross-VLAN, cross-site)

**Checklist item structure (data model suggestion):**

- `id`, `title`, `why_it_matters`, `where_to_run` (device), `commands`, `expected_patterns`, `common_failures`, `next_steps`

**User workflow:**

- Student clicks **Validation** in the app
- App shows checklist; each item has **Copy Command** and shows expected key lines
- Student manually marks items as Pass/Fail while executing in Packet Tracer

**Language (v0):** English only

**Persistence (v0):** Stateless (no saved Pass/Fail progress; checklist is regenerated from the export outputs each time)

#### checklist.json (Proposed Schema v0)

```json
{
  "meta": {
    "lab_id": "string",
    "lab_name": "string",
    "seed": 0,
    "generated_at": "YYYY-MM-DDTHH:MM:SSZ",
    "version": "0.1"
  },
  "context": {
    "family": "hq_branch_wan|small_office",
    "branches": 0,
    "wan_subnet": "10.254.0.0/24",
    "ospf": { "process_id": 1, "area": 0 }
  },
  "sections": [
    {
      "id": "identity_cabling",
      "title": "Identity & Cabling",
      "items": [
        {
          "id": "wan_port_map",
          "title": "WAN switch port map matches BR identities",
          "why_it_matters": "Avoids branch identity swaps (BR1/BR2) and broken OSPF adjacency.",
          "where_to_run": { "device": "S_WAN", "type": "switch" },
          "commands": ["show interfaces status"],
          "expected_patterns": ["Fa0/1", "Fa0/2"],
          "common_failures": ["Branch router plugged into wrong WAN port"],
          "next_steps": ["Compare against wan/wan-port-map.csv"]
        }
      ]
    }
  ]
}
```

#### Preflight Validator Rules (Derived from v0 safeguards A/C/D)

**A: Identity-locking WAN switch**

- Compute deterministic WAN mapping: `S_WAN Fa0/1=HQ`, `Fa0/(i+1)=BRi`.
- Fail if any required WAN port does not exist.
- Fail if any site is missing a WAN link.
- Fail if WAN IP assignment duplicates any other router WAN IP.

**C: Allowed-VLAN completeness**

- For each site, compute `vlans_used_on_access_ports`.
- Fail if trunk port missing.
- Fail if `allowed_vlans` does not include every VLAN used on access ports.
- Fail if any role maps to a VLAN ID that is not present in the site’s VLAN plan.

**D: OSPF completeness**

- Fail if any router is missing OSPF configuration on the WAN subnet (`10.254.0.0/24`).
- Fail if any site VLAN subnet is missing from OSPF advertisements.
- Fail if router-ids are not unique/deterministic.
- Fail if expected neighbor count is impossible given branch count (sanity check for topology completeness).

#### Preflight Export Policy (v0)

**Mode:** Block export on preflight failure.

**Rationale:** v0 must behave like a compiler, not a best-effort tool. If the generated network is wrong, do not export; otherwise students will lose trust.
