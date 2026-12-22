"""AH-64D BLK.II DTC cartridge builder.

Schema mined from ``CoreMods/aircraft/AH-64D/DTC``. Everything goes in
``NAV.Mission_1``:

* ``Lines`` -- the front line as TSD lines.
* ``Areas`` -- a box around each tanker orbit.

The point partitions (``WPTHZ``, ``CTRLM``, ``TGT``) and the routes stay
disabled, so the aircraft keeps the mission's own route. A target point would
need its ground height for the TADS to slave to it, and the generator has no
source for one. ``setData`` lays the cartridge over the editor's defaults, so the
sections left out keep the aircraft's own values.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from game.missiongenerator.dtc.cartridge import DtcCartridge
from game.missiongenerator.dtc.common import red_land_boundary, support_boxes

if TYPE_CHECKING:
    from game import Game
    from game.missiongenerator.aircraft.flightdata import FlightData
    from game.missiongenerator.missiondata import MissionData

APACHE_UNIT_TYPE = "AH-64D_BLK_II"

#: The ``DtcOptions`` sections this cartridge can carry, as the DTC tab names them.
APACHE_SECTIONS = {
    "flot_and_zones": "Front line",
    "friendly_orbits": "Tanker orbits",
}

#: The editor keeps a TSD line of 2-4 vertices and deletes any other
#: (``NAV/Lines.lua``); an area has exactly 4 (``NAV/Areas.lua``).
MAX_LINES = 15
MAX_LINE_VERTICES = 4
AREA_VERTICES = 4
#: The boundary is asked for runs this long, then split into 4-vertex lines.
BOUNDARY_RUNS = 3
BOUNDARY_RUN_POINTS = 10
MAX_SUPPORT_BOXES = 3
#: The line style of a plain TSD line in an editor-saved cartridge.
_LINE_TYPE = 6

#: The editor's ten route slots, in its own order and spelling (two carry a
#: trailing space).
_ROUTE_NAMES = [
    "ALPHA",
    "BRAVO",
    "DELTA",
    "ECHO ",
    "HOTEL",
    "INDIA",
    "LIMA ",
    "OSCAR",
    "ROMEO",
    "TANGO",
]


def _chunks(corners: list[tuple[float, float]]) -> list[list[tuple[float, float]]]:
    """A long line as consecutive 4-vertex lines that share their joining corner."""
    step = MAX_LINE_VERTICES - 1
    return [
        corners[start : start + MAX_LINE_VERTICES]
        for start in range(0, max(len(corners) - 1, 1), step)
        if len(corners[start : start + MAX_LINE_VERTICES]) >= 2
    ]


def _line(name: str, piece: list[tuple[float, float]]) -> dict[str, Any]:
    return {
        "note": name,
        "text": "",
        "type_num": _LINE_TYPE,
        "vertices": [{"x": x, "y": y} for x, y in piece],
    }


def _area(name: str, corners: list[tuple[float, float]]) -> dict[str, Any]:
    """The editor's own shape for a new area (``NAV/Areas.lua``)."""
    return {
        "note": name,
        "vertices": [{"x": x, "y": y} for x, y in corners],
        "caption_pos": [],
        "center_pos": {"x": 0, "y": 0},
    }


def _empty_mission() -> dict[str, Any]:
    return {
        "Points": {
            "WPTHZ": {"isEnabled": False, "POINTS": []},
            "CTRLM": {"isEnabled": False, "POINTS": []},
            "TGT": {"isEnabled": False, "POINTS": []},
        },
        "Routes": [
            {"isEnabled": False, "Name": name, "POINTS": []} for name in _ROUTE_NAMES
        ],
        "Lines": [],
        "Areas": [],
        "Zones": {"NFZ": [], "PFZ": []},
    }


def build_apache_cartridge(
    flight: FlightData, mission_data: MissionData, game: Game, name: str
) -> DtcCartridge:
    options = flight.dtc_options
    mission = _empty_mission()
    if options.flot_and_zones:
        for line_name, points in red_land_boundary(
            game, BOUNDARY_RUNS, BOUNDARY_RUN_POINTS
        ):
            for piece in _chunks(points):
                if len(mission["Lines"]) < MAX_LINES:
                    mission["Lines"].append(_line(line_name, piece))
    if options.friendly_orbits:
        for box_name, box in support_boxes(mission_data, MAX_SUPPORT_BOXES, flight):
            corners = box[:-1] if len(box) > 1 and box[0] == box[-1] else box
            if len(corners) == AREA_VERTICES:
                mission["Areas"].append(_area(box_name, corners))

    terrain = game.theater.terrain.name
    data: dict[str, Any] = {
        "type": APACHE_UNIT_TYPE,
        "name": name,
        "terrain": terrain,
        "NAV": {
            "MissionFile": 1,
            "Mission_1": mission,
            "Mission_2": _empty_mission(),
        },
    }
    return DtcCartridge(
        name=name, unit_type=APACHE_UNIT_TYPE, terrain=terrain, data=data
    )
