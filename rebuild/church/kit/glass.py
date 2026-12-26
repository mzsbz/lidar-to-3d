"""Clear and coloured panes. Runs in Blender only.

The church has no inside, so nothing could be seen through a pane. All kinds are therefore dark
bodies with a smooth, slightly wavy skin that mirrors the sky, which is what a window looks like by
day from outside.

Where each colour comes from:

- clear glass: the lower panes of the middle window of the front
- dark glass: the third window of the right nave wall. The laser went through it, but for about
  twenty points on each pane, and the camera saw them nearly black: 25, 25, 29 beside a leaf of 185,
  197, 230. The front panes have 94, 100, 116 beside 237, 239, 241
- coloured glass: the fan at the top of the same window

The waves and the dust are invented. No two panes of a window look alike: old ones differ in colour,
and each hangs a little askew. What a window stores on its panes as `TONE`, from -1 to 1, moves a
pane towards one of the two colours of its glass. Where it is missing, the glass is plain.
"""

from typing import Any

import bpy  # pyright: ignore[reportMissingImports]

from rebuild.church.kit.patterns import Patterns
from rebuild.for_blender.nodes import Colour, srgb

TONE = "pane"


def clear() -> Any:
    return _pane("Clear glass", srgb(60, 70, 84), srgb(76, 90, 92), 401)


def dark() -> Any:
    """Clear glass that mirrors little, with a dark room behind it."""
    return _pane("Dark glass", srgb(25, 27, 31), srgb(33, 36, 40), 441, dusty=0.08)


def coloured() -> Any:
    """Violet, as in the fans of the front. Over the main door most of it is a dull purple."""
    return _pane("Coloured glass", srgb(64, 53, 98), srgb(74, 66, 132), 421, dull=srgb(66, 56, 78))


def _pane(
    name: str,
    dark: Colour,
    light: Colour,
    seed: int,
    dusty: float = 0.22,
    dull: Colour | None = None,  # at the tone -1, if that is no more of the dark colour
) -> Any:
    result = bpy.data.materials.new(name)
    s = Patterns(result)
    n = s.n
    depth = s.total(s.clouds(1.6, seed, 4, 0.5), s.times(s.clouds(7, seed + 1, 4, 0.55), 0.4))
    depth = n.add(depth, s.times(n.attribute(TONE), 1.4))
    colour = n.mix(n.step(depth, -1.8, 1.8), dark, light)
    if dull is not None:
        colour = n.mix(n.step(n.attribute(TONE), 0.0, -1.0), colour, dull)
    dust = s.total(s.clouds(3, seed + 2, 5, 0.55), s.times(s.clouds(60, seed + 3, 3, 0.6), 0.12))
    colour = s.veil(colour, srgb(150, 146, 138), dust, 0.0, 3.4, dusty)
    rough = n.step(dust, -1.0, 3.0, 0.06, 0.3)
    wave = n.bump(s.clouds(3, seed + 4, 1, 0.4), 0.0005)
    n.finish(colour, rough, wave, IOR=1.52, Specular_IOR_Level=0.6)
    return result
