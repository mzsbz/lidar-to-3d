"""Zones and rough shapes of the small house. The rear wing is its last half metre."""

from rebuild.volumes import Shape, box

HALF = 3.0  # half the width
FRONT_BACK = 0.4  # where the front wall ends and the nave begins
NAVE_BACK = 7.5
BACK = 8.0
WALLS, RAISED = 4.0, 6.0

# Above the ground, whose points belong to the surroundings.
ZONES = {
    "front": [(-3.5, -0.6, 0.02, 3.5, 0.4, 7.0)],
    "towers": [(-3.5, 0.4, 4.4, 3.5, 3.0, 7.0)],
    "nave": [(-3.5, 0.4, 0.02, 3.5, 7.5, 4.4)],
    "rear_wing": [(-3.5, 7.5, 0.02, 3.5, 8.6, 4.4)],
    "surroundings": [(-7.0, -6.0, -1.0, 7.0, 12.0, 0.02), (3.5, -6.0, 0.02, 7.0, 12.0, 7.0)],
}


def rough() -> dict[str, list[Shape]]:
    return {
        "front": [box("Rough front", (-HALF, 0, 0, HALF, FRONT_BACK, RAISED))],
        "towers": [
            box("Rough left bell", (-1.8, 1.1, 4.7, -1.2, 1.7, 5.3)),
            box("Rough right bell", (1.2, 1.1, 4.7, 1.8, 1.7, 5.3)),
        ],
        "nave": [box("Rough nave", (-HALF, FRONT_BACK, 0, HALF, NAVE_BACK, WALLS))],
        "rear_wing": [box("Rough rear wing", (-HALF, NAVE_BACK, 0, HALF, BACK, WALLS))],
        "surroundings": [box("Rough ground", (-7, -6, -0.2, 7, 12, 0))],
    }
