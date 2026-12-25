"""The front wall with its ledge, and a door handle that nobody has seen."""

from rebuild.for_blender.site import Site, mesh_object
from rebuild.volumes import box


def build(site: Site) -> None:
    v = site.volumes
    wall = box("wall", (-v.HALF, 0, 0, v.HALF, v.FRONT_BACK, v.RAISED))
    site.add(mesh_object(wall), "Front wall", entry=6, seen="seen")
    ledge = box("ledge", (-v.HALF, -0.4, 2.8, v.HALF, 0, 3.0))
    site.add(mesh_object(ledge), "Ledge", entry=1, seen="seen")
    handle = box("handle", (0.9, -0.05, 1.0, 1.0, 0, 1.1))
    site.add(mesh_object(handle), "Door handle", entry=10, seen="invented")
