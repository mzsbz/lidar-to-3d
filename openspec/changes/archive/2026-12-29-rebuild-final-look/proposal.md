# Proposal

Tracking issue: #72

## Why

The church is finished on all sides, and the user judges it next, from pictures on a phone. Four of the nine film pictures do not do it justice: the floor lies in waves, the left side and the back are nearly black, and the back is seen from too far away.

## What Changes

This is step 7, the last one, of [the map](../../../../docs/arcs/open/agent-rebuild/map.md). It touches the light, the floor and the cameras of the film pictures, and four small colours in the regions **nave**, **rear wing** and **front**. No part of the church changes its shape.

- **An even floor.** The film pictures stand on one plane, laid as high as it goes below the edge of the ground. The side of the ground reaches down to it. It is lit evenly, and it is still no part of the church file.
- **A film camera can have a sun of its own**, with the same height and warmth, only from another side. *left-side*, *air*, *back-left* and *back-right* get one, as if the photographer had come at another hour. All others keep the approved sun, so the church in *main*, *straight-on* and *door* stays as it is.
- **The back is seen closer:** *back-left* and *back-right* get a longer lens and look a little higher. They stand where they stood.
- **Four small colours:** the slab beside the left bell chamber (233), the ledge behind the cover of the gable (33), the ends of the roof tiles, and a little more violet in the back wall of the rear wing.
- **Large pictures:** `film --large` draws them twice as wide and high, 3840 by 2160 for the church. All nine are drawn so in the afternoon, for the user to judge.

Left out: the limits of time (#67) and the size of the review page (#70), any other change to the church, and anything beyond the edge of the scan. Nothing in `src/` changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `rebuild-film`: a film camera can say where the afternoon sun stands, the floor is one plane below the ground, and film pictures can be drawn large.

## Impact

- **Code:** `rebuild/floor.py`, `film.py`, `views.py`, `building.py`, `__main__.py` and `for_blender/pictures.py`.
- **Colours:** `rebuild/church/nave/behind_towers.py`, `front/gable.py`, `kit/roofs.py`, `kit/worn_plaster.py`.
- **Data:** the film cameras in `rebuild/church/building.toml`.
- **Documents:** `rebuild/README.md` and `design-look.md` of the arc.
- **Dependencies:** none. Nothing needs a GPU.
