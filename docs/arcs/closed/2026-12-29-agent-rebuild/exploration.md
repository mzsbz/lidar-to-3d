# Exploration: a clean church, rebuilt by an agent

Written on 2026-12-25 from a conversation with the user. It rests on this repository's code and records, on the pictures of the church in `out/pictures/`, and on a short search of the web. **Nothing here was tried when it was written.** The first experiment has been run since: see [the tower test](2026-12-25-tower-test.md). The proposals are proposals; what the user decided is in [arc.md](arc.md).

## The starting point

The user asked for much better results with the help of agents, and named three ideas: agents that model in Blender from pictures, removing the light from the texture and making PBR materials, and splitting the church into a hierarchy of roof, walls and windows.

What the pipeline gives today, on the church:

| Today | Consequence |
| --- | --- |
| One node, one mesh, one material | Nothing can be selected, replaced or given its own material |
| About 1 million triangles, from points thinned to 1.8 cm | Good overall shape; ragged windows, ledges and thin parts |
| Base colour only, 1.06 cm per pixel | No normal map, one fixed roughness |
| Sun and shadows are in the scan's colours | The viewer lights an already lit surface |
| Only positions and colours in the file | No photos, camera positions, normals or intensity to work from |

## The idea

The agent builds the church anew, from named parts with new materials. The scan says how large everything is and where it goes. That turns the other two ideas into by-products:

- **Hierarchy.** The agent creates `tower_left/belfry/arch` as an object of its own. No broken mesh has to be cut up.
- **Light and materials.** The materials are new, so there is no sunlight to remove. The scan gives hints for colours and shows where stains and wear belong.

```
scan --> current pipeline --> faithful model (a result of its own, as today)
                 |
                 +--> mesh, texture, clouds --> reference pack --> agent --> clean church
                                                      ^              |
                                                      +-- compare ---+
```

## What the pipeline's files are used for

| File | Use |
| --- | --- |
| Mesh | A locked ghost in Blender to model over; outlines, cross-sections, depth and normal pictures |
| Texture | Reference pictures, colours, a guide for stains and wear |
| Colour cloud, 0.9 cm | Close-ups and measurements, such as window trim and cornice profiles |
| Original scan, about 2 mm | The finest parts only, such as the profile of a roof tile |

`--keep-work` already keeps the mesh and both clouds, so the first trial needs no change to the program.

**The scan decides size and position; the agent decides what the thing is.** Without that rule the agent may copy the scan's faults: holes, melted ledges, lumpy edges. A ragged hole with a frame around it is a window, and gets modelled as one.

## Steps

1. **Reference pack.** Straight-on views of every side and the roof, close-ups, depth and normal pictures, cross-sections, main dimensions. Agents in public demos guess proportions from pictures; here they can be measured.
2. **Blockout.** Nave, rear wing, towers and roof planes, fitted to the scan within a few centimetres.
3. **Parts.** One good window, door, belfry arch, cornice and roof tile, each reused with small variations.
4. **Materials.** Clean terracotta, plaster, painted trim and glass first, then dirt and wear where the scan shows them.
5. **Surroundings.** New trees, paving and light. The scanned trees are replaced. The ground's real unevenness may shape a new surface.

**Two checks, for different things.** The distance to the scan rules the blockout. Pictures side by side rule the detail. A perfect distance everywhere would mean that the scan's broken ledges were copied too.

## The first experiment: one tower

A tower has arches, trim, a spire and a bell, so it asks for most of what the church asks for.

| Run | What Opus 5.6 gets |
| --- | --- |
| 1 | Pictures only |
| 2 | The full reference pack |

- **It answers one question:** whether the scan really beats working from pictures. A comparison with GPT-6.3 Astra was considered and left out, because the user decided on Opus 5.6 in Claude Code, on the subscription and without API calls.
- **The same for both:** the brief, the Blender version, the limit on rounds, and the lighting of the final pictures.
- **"Pictures only" means renders of today's model**, because the scan came without photos. They show the scan's faults, which real photos would not.
- **Judged by:** the user, on pictures that do not say which run they come from; the distance to the scan on the large shapes; and the time and share of the subscription's limits each run takes.
- **One run each is a hint, not proof.** The same model can do better or worse the next time.

## Where it will probably struggle

- **Curved ornament:** the scrolled gable and the spires. Outlines traced from the scan should help.
- **Hidden places:** they are invented. That is acceptable for this goal.
- **Looking too perfect:** straight edges and even tiles look computer-made. Bevels, sag and variation have to be asked for.
- **Too many rounds:** one paper saw quality fall or stall after about three. A round that makes things worse has to be thrown away.

## What the search found

How far each source was read matters, so it is stated.

| Source | What it says | How it was read |
| --- | --- | --- |
| [CineRecon](https://arxiv.org/abs/2610.16577) | Agents rebuild a video's scene in Blender. Opus 5.5 scored 76.6 with refinement and 66.4 without. A vision model scored them; geometric error was not measured | Full text in part, the rest as a summary |
| [Planner-Actor-Critic](https://arxiv.org/abs/2601.05016) | Text to model. Quality falls or settles after often three rounds. No figures given | Full text |
| [MeshCoder](https://arxiv.org/abs/2508.14879) | Point cloud to Blender code, part by part, for single objects of 41 kinds, not buildings | Full text in part, the rest as a summary |
| [BlenderWorld](https://arxiv.org/abs/2610.23986) | GPT-6 Astra 79.9, Opus 5 73.0. Older versions than the two of interest | Search result only |
| [UnderOneFacade](https://arxiv.org/abs/2607.02018) | The best models for labelling points of facades reach at most 33 IoU on fine classes | Abstract only |

Posts and vendor pages show GPT-6.3 Astra and Opus 5.6 building scenes in Blender from reference pictures. They were read as search results only, and many come from companies that sell related tools. **No independent comparison of these two models in Blender was found, and no published case of an agent rebuilding a building from a scan.**

## Alternatives, and why they lost

- **Improve the scanned model: split it, remove its light, replace only repeated parts.** This was the first proposal, and it suits a faithful record. The user wants a clean asset, where scanned surfaces with baked sunlight and soft edges would stand out beside new ones.
- **Label the mesh first**, by finding roof, walls and windows in rendered pictures and carrying the labels back to the triangles. Not needed when the agent creates named parts. It would come back if the faithful model should get a hierarchy.
- **Remove the light from the scan's texture.** Soft shading could be divided out, but hard shadows are difficult, a long capture may hold several positions of the sun, and blown-out plaster has lost its detail. New materials avoid all three.
- **A normal map from the scan for today's model.** The safest gain for the faithful model, since it is measured detail that is thrown away today. It does not serve this goal and could be a change of its own. Mirrored patches in the UVs would need care ([design-texturing.md](../../closed/2026-12-24-scan-to-model/design-texturing.md)).

## What the map would have to settle

- **The boundary to the pipeline.** [scan-to-model.md](../../../architecture/scan-to-model.md) says that no later stage adds geometry and that no stage requires a GPU. A separate step after export leaves both rules true for the pipeline.
- **How Blender is driven.** The project always runs Blender headless, with fixed flags (`openspec/config.yaml`). An agent that writes scripts fits that; a live Blender session driven over MCP does not.
- **What can be tested.** An agent's result differs from run to run. The reference pack and the checks can be tested like the rest of the program; the look of the church cannot.
- **Credit.** The scan is CC BY 4.0. An asset made from it that is published credits Paiva, Cogima, Dezen-Kempter and Carvalho.

## Also useful

The church's [Zenodo record](https://doi.org/10.5281/zenodo.2609498) holds `gt_boa_morte.7z`, the same church with its architectural parts marked by hand. It was not downloaded. It could show the agent where one part ends and the next begins, and it could measure any automatic labelling.
