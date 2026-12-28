# Architecture: the rebuilt church

How the rebuild is put together: its parts, who owns what, and the decisions behind it. It was the map of the arc `agent-rebuild`, closed on 2026-12-29 with every step built, and is kept as it was agreed. It holds for the branch `rebuild` only, because `main` does not have the rebuild. The rules of the checks and of the look are in the design documents next to [the arc's record](../arcs/closed/2026-12-29-agent-rebuild/arc.md).

It was agreed with the user on 2026-12-25. It rests on [the tower test](../arcs/closed/2026-12-29-agent-rebuild/2026-12-25-tower-test.md) and on renders of today's model of the whole church. The reasons for the approach are in [exploration.md](../arcs/closed/2026-12-29-agent-rebuild/exploration.md).

**Goal:** the whole church as a clean, cinematic Blender asset, built anew by an agent, with the scan as its blueprint.

## Shape

```
scan --> crops at full detail --+
                                +--> blueprint --> parts list
current pipeline --> model -----+        |             |
                                         v             v
                       volumes --> kit --> regions --> church --> checks --> user
                                              ^                     |
                                              +------- repair ------+
```

## Kinds of thing

| Kind | What it is | Owned by | Kept in |
| --- | --- | --- | --- |
| Church frame | The one coordinate system: metres, Z up, the front faces -Y, the origin on the ground at the middle of the front | blueprint | git |
| Blueprint | Straight-on views, sections, the scan's mesh and its finest points, all in the church frame | blueprint | `out/`, made again by script |
| Parts list | Every thing the scan shows, small ones included, with its region and how well the scan shows it | blueprint | git |
| Volumes | The rough shapes of the whole church, and the dimensions where regions meet: wall lines, heights, roof slopes | volumes | git |
| Kit | The materials, and the builders of parts used more than once: window, door, balcony, cornice, roof tile | kit | git |
| Region | One part of the church, built by its own script from the kit and the volumes | itself | git |
| Part | One named object in Blender, in a hierarchy, marked *seen*, *partly seen* or *invented* | its region | the church file |
| Church file | The assembled `.blend`, made by one command from nothing | assembly | `out/` |
| Check report | The result of the four checks for a region or the whole | checks | `out/` |

## Regions

| Region | Contains |
| --- | --- |
| Front | The wall between the towers, curved gable, clock, cross, three windows with balconies, main door, steps |
| Towers | Both towers. The left one starts from run 2 of the tower test. The right one is measured on its own: it looks about 25 cm lower |
| Nave | Both long sides with their windows and doors, the large tiled roof, the back wall above the rear wing |
| Rear wing | The tall middle part, the two low side roofs, the walls and barred windows |
| Surroundings | Forecourt and sloping ground, up to where the scan ends |

A region reads the volumes and the kit, and never another region. A region that needs a new shared part or another shared dimension asks for it in the kit or the volumes, and does not make its own copy.

## Order

1. **Skeleton, one change:** the blueprint of the whole church, the parts list, the volumes, an assembly that runs with empty regions, and the four checks. The user looks through the parts list.
2. **Kit**
3. **Front and towers.** Then **the user judges the front, and the arc goes on only if it is good enough.** It comes first because it has the hardest shapes and is the most likely main shot.
4. **Nave**
5. **Rear wing**
6. **Surroundings**
7. **Final look:** wear, light and film shots of the whole. The user judges the result.

*Amended on 2026-12-27: nave and rear wing do not wait for that judgement, see [Amendments](#amendments).*

Every step after the skeleton is one change or a few. If each building step takes about as long as a tower did, the agent needs some 4 to 6 hours in all. That is a rough guess from a single comparison.

## Decisions

1. **The pipeline stays as it is.** The rebuild is a separate step that reads the pipeline's files. The `lidar-to-3d` command does not run it, and [scan-to-model.md](scan-to-model.md) stays true: no stage adds geometry, and none requires a GPU.
2. **The code lives in a folder of its own, `rebuild/`, outside the installed package.** The blueprint and the checks are ordinary tested code. The church's own scripts are in `rebuild/church/`. The skeleton extends the lint, type and test checks to this folder. Large files stay in `out/`, which git ignores.
3. **Blender runs headless, through `blender.py`**, with the flags `openspec/config.yaml` requires. There is no live session driven over MCP.
4. **The scripts are the source.** One command builds the church file from nothing, and twice in a row gives the same parts and triangles. Nothing is corrected by hand in the `.blend`, because the next build would lose it. Blender files and renders are kept as well.
5. **Four checks for every region:** the parts list ticked off, the distance to the scan, the thinly scanned surfaces on their own, and pictures from fixed cameras. The tower test showed that the distance alone misses a missing conductor and a wrong ledge.
6. **Tests cover the tools, not the taste.** Blueprint, checks and assembly have tests. Whether the church looks good is judged by the user.
7. **Opus 5.6 builds at `xhigh`, one agent at a time**, in Claude Code on the user's subscription. This project sets effort in agent definitions, and `apply` runs at `medium`, so the skeleton adds a definition for modelling. *Amended on 2026-12-27: one for each change, and two changes at a time, see [Amendments](#amendments).*
8. **No scanned triangle and no scanned picture ends up in the church.**

## What the church looks like

- **In the condition the scan shows.** The real colours: a freshly painted blue and white front, faded red sides. Repair patches, peeled paint, cracks, stains and writing stay where they are, as the parts list names them. They are made in new materials that copy the scan's pictures; the pictures themselves are not used, because they hold sun glare, shadows, leaves and holes.
- **The main door is closed.** It is open in the scan, which shows its two leaves swung inwards and only scraps of the inside. No interior is built. The belfries are open and are built inside as far as one can see.
- **Around it:** steps, forecourt and ground, with a clean edge where the scan ends. No car, people, poles or signs, and nothing that grows higher than grass and weeds.

## Design sittings

Each brings its open questions to the user once, before its first change:

- **Blueprint and checks**, before the skeleton: format of the parts list, which surfaces count as thinly scanned, the limits of the checks.
- **Look**, before the kit: materials, how much wear, cameras and light of the fixed pictures.
- **Each region**, before it is built: its parts list, and what has to be invented. This can be short. *No longer, see below.*

**2026-12-26: the regions have no sitting any more.** The user wants less to decide. The plan of each region and `modeller` decide by the scan and the agreed design, and write down what they decided. The user sees the result.

## Out of scope

Other buildings, a real-time version and baked materials, and the interior.

## Credit

The scan is by Paiva, Cogima, Dezen-Kempter and Carvalho, [CC BY 4.0](https://doi.org/10.5281/zenodo.2609498). Whatever is published from this work names them.

## Amendments

One to the structure, which `arc.md` counts:

- **2026-12-27: two changes at a time.** What was wrong: decision 7 lets one agent work at a time, and the order lets the nave wait until the user has judged front and towers. The computer is idle most of that time, because the time goes into the agent's thinking. The new rule: **one `modeller` for each change, and two changes at a time if they fill different regions.** So `rebuild-nave` builds nave and rear wing in one change, beside `rebuild-towers` and before that judgement. Heavy commands still run one at a time over both changes, because two checks at once do not fit into 15 GB of memory. The regions, who owns what, and the rest of the order stay, and no region that is already filled becomes invalid. The user decided it. If they do not like the look of the front, what they say is repaired in the kit and in all three regions.

The look was changed twice as well, which does not count:

- **2026-12-26: the condition is kept.** The map wanted wear without the grey repair patches, and called a faithful record of the damage out of scope. When the user reviewed the parts list, they decided to keep the condition of the building as it was captured. Decision 8 stays: the condition is copied in new materials. Nothing was built with the earlier rule.
- **2026-12-28: the surroundings end where the scan ends, and nothing is planted.** The map promised new trees around the church. The user saw trials of both a landscape up to the horizon and two trees grown by script, and decided against them: "dont extend the land. keep the clean edge to where the scan ended. if something is only partially in the scan (trees) exclude it." And then: "lets drop all the trees". The session decided in their place that the shrubs go too, because only one group is whole in the scan, and that the street stays out, because it would break the edge. So:
  - The ground ends at five straight lines along the border of the scanned ground, and its side goes 40 cm straight down.
  - What the scan cuts off, such as the kerbs of the lawns and at the street, is left out as a whole and stays on the list with the reason. What only leaves or a car hide is built.
  - The film pictures get a light neutral floor that fades into the horizon. It is not in the church file.
