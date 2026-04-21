from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Device:
    name: str
    type: str
    model: str


@dataclass(frozen=True)
class Link:
    a_device: str
    a_port: str
    b_device: str
    b_port: str
    cable_type: str


@dataclass(frozen=True)
class VlanRole:
    role: str
    vlan_id: int


@dataclass(frozen=True)
class Site:
    name: str
    index: int


@dataclass(frozen=True)
class Lab:
    meta: dict
    requirements: dict
    devices: list[Device]
    links: list[Link]
    role_vlan_mapping: list[VlanRole]
    vlan_plan: list[dict]
    trunk_plan: list[dict]
    wan_port_map: list[dict]
    ospf_plan: list[dict]
    ip_plan: list[dict]
    checklist: dict
    ping_matrix: list[dict]
