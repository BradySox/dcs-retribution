"""The AH-64D cartridge, against ED's own descriptor (``AH-64D/DTC``)."""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any, Optional

import pytest
from dcs.mapping import Point
from dcs.terrain import Caucasus

from game.ato.dtcoptions import DtcOptions
from game.ato.flighttype import FlightType
from game.ato.flightwaypointtype import FlightWaypointType
from game.missiongenerator.dtc.apache import build_apache_cartridge

TERRAIN = Caucasus()


def _flight(
    callsign: str,
    flight_type: FlightType,
    waypoints: list[Any],
    package: Any,
    options: Optional[DtcOptions] = None,
) -> Any:
    return SimpleNamespace(
        callsign=callsign,
        flight_type=flight_type,
        waypoints=waypoints,
        route=waypoints,
        package=package,
        friendly=SimpleNamespace(is_blue=True),
        dtc_options=options or DtcOptions(),
        patrol_speed=None,
    )


def _build(
    monkeypatch: pytest.MonkeyPatch, options: Optional[DtcOptions] = None
) -> Any:
    def waypoint(kind: FlightWaypointType, x: float, y: float) -> Any:
        return SimpleNamespace(waypoint_type=kind, position=Point(x, y, TERRAIN))

    flight = _flight(
        "Gunslinger 1",
        FlightType.CAS,
        [waypoint(FlightWaypointType.TAKEOFF, 0, 0)],
        object(),
        options,
    )
    tanker = _flight(
        "Arco 1",
        FlightType.REFUELING,
        [
            waypoint(FlightWaypointType.PATROL_TRACK, 0, 0),
            waypoint(FlightWaypointType.PATROL, 0, 40000),
        ],
        object(),
    )
    front = [(float(n * 1000), 0.0) for n in range(10)]
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.flot_segments",
        lambda g: [("Front", front)],
    )
    game: Any = SimpleNamespace(
        theater=SimpleNamespace(terrain=TERRAIN, controlpoints=[])
    )
    mission_data: Any = SimpleNamespace(flights=[flight, tanker])
    cartridge = build_apache_cartridge(flight, mission_data, game, "Test")
    return json.loads(cartridge.to_json())["data"]


def test_the_mission_route_is_left_alone(monkeypatch: pytest.MonkeyPatch) -> None:
    data = _build(monkeypatch)
    assert data["terrain"] == TERRAIN.name
    mission = data["NAV"]["Mission_1"]
    for partition in mission["Points"].values():
        assert partition == {"isEnabled": False, "POINTS": []}
    assert not any(route["isEnabled"] for route in mission["Routes"])


def test_front_line_and_tanker_box(monkeypatch: pytest.MonkeyPatch) -> None:
    mission = _build(monkeypatch)["NAV"]["Mission_1"]
    # Ten points become three 4-vertex lines that share their joining corners.
    lines = [line["vertices"] for line in mission["Lines"]]
    assert [len(vertices) for vertices in lines] == [4, 4, 4]
    assert lines[0][-1] == lines[1][0]
    assert [len(area["vertices"]) for area in mission["Areas"]] == [4]


def test_switched_off_sections_stay_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    options = DtcOptions(flot_and_zones=False, friendly_orbits=False)
    mission = _build(monkeypatch, options)["NAV"]["Mission_1"]
    assert mission["Lines"] == [] and mission["Areas"] == []
