"""The simulated Savanna Fresh cold-chain fleet.

This is the single source of truth for branches, storage rooms and sensors;
both the database seeding and the IoT simulator use it. All entities are
simulated for the BIT 2401 lab - no real hardware is involved.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Branch:
    branch_id: str
    branch_name: str
    city: str


@dataclass(frozen=True)
class StorageRoom:
    storage_room_id: str
    branch_id: str
    room_name: str
    target_min_c: float
    target_max_c: float
    capacity_litres: int


@dataclass(frozen=True)
class Sensor:
    sensor_id: str
    storage_room_id: str
    sensor_type: str


BRANCHES: list[Branch] = [
    Branch("BR-NBO", "Savanna Fresh - Nairobi Cold Hub", "Nairobi"),
    Branch("BR-NKR", "Savanna Fresh - Nakuru Depot", "Nakuru"),
    Branch("BR-MSA", "Savanna Fresh - Mombasa Port Store", "Mombasa"),
]

STORAGE_ROOMS: list[StorageRoom] = [
    StorageRoom("ROOM-NBO-01", "BR-NBO", "Chilled Produce Room A", 2.0, 5.0, 18000),
    StorageRoom("ROOM-NBO-02", "BR-NBO", "Dairy & Eggs Room", 2.0, 6.0, 9000),
    StorageRoom("ROOM-NKR-01", "BR-NKR", "Cold Room M-118", 1.0, 6.0, 12000),
    StorageRoom("ROOM-MSA-01", "BR-MSA", "Seafood Chiller", -1.0, 4.0, 6000),
]

SENSORS: list[Sensor] = [
    Sensor("CR-NBO-01A", "ROOM-NBO-01", "temperature_humidity"),
    Sensor("CR-NBO-01B", "ROOM-NBO-01", "temperature_humidity"),
    Sensor("CR-NBO-02A", "ROOM-NBO-02", "temperature_humidity"),
    Sensor("CR-M118", "ROOM-NKR-01", "temperature_humidity"),
    Sensor("CR-MSA-01A", "ROOM-MSA-01", "temperature_humidity"),
    Sensor("CR-MSA-01B", "ROOM-MSA-01", "temperature_humidity"),
]

ROOM_BY_ID = {r.storage_room_id: r for r in STORAGE_ROOMS}
SENSOR_BY_ID = {s.sensor_id: s for s in SENSORS}
BRANCH_BY_ID = {b.branch_id: b for b in BRANCHES}


def room_for_sensor(sensor_id: str) -> StorageRoom | None:
    s = SENSOR_BY_ID.get(sensor_id)
    return ROOM_BY_ID.get(s.storage_room_id) if s else None
