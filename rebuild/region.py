"""The parts of a building that are modelled on their own."""

from enum import StrEnum


class Region(StrEnum):
    """The parts of a building that have a script each, in the order in which they are built."""

    FRONT = "front"
    TOWERS = "towers"
    NAVE = "nave"
    REAR_WING = "rear_wing"
    SURROUNDINGS = "surroundings"

    @property
    def shown(self) -> str:
        """For people. It is also the name of the region's topmost object in Blender."""
        return self.value.replace("_", " ").capitalize()
