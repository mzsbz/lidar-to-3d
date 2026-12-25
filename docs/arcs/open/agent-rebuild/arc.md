status: exploring
opened: 2026-12-25

# Agent rebuild

An optional step after the current pipeline: an agent rebuilds a scanned building in Blender as a clean, good-looking asset, with the scan as its blueprint. The sample is the church. The thinking behind it, with the evidence and the alternatives that lost, is in [exploration.md](exploration.md).

One tower was built twice as a trial, and it worked: see [the tower test](2026-12-25-tower-test.md). Nothing is built into the program and no map is ratified.

## What the user decided

2026-12-25:

- It is an optional step after the current pipeline, which keeps giving its faithful model.
- The goal is a clean, good-looking asset, not a faithful record of the church. The question is how far this can be pushed.
- Cinematic quality comes first. A real-time version is baked from it later.
- An agent models the church in Blender. The interest comes from what people show of Opus 5.6 and GPT-6.3 Astra.
- The agent is Opus 5.6 in Claude Code, on the user's subscription. Nothing calls a model's API, so the program needs no key and no model of its own.
- The pipeline's mesh, texture and clouds are the blueprint. No scanned triangle and no scanned texture ends up in the asset.

After the tower test, the same day:

- The arc goes on, with the full blueprint and the distance tool.
- Every part is marked as seen, partly seen or invented.
- Small objects are checked one by one, not only by the distance over the whole.
- The look comes next: walls with believable wear, and materials that are baked so that they work outside Blender.

## Progress

- [x] Exploration written down
- [x] Tower test: one tower, built by Opus 5.6 with and without the full blueprint. The full blueprint won
- [ ] Open questions answered
- [ ] Map

## Next step

The map sitting for the whole church. It answers the open questions below and settles the points in [exploration.md](exploration.md#what-the-map-would-have-to-settle), together with what [the tower test](2026-12-25-tower-test.md#what-follows-for-the-map) adds.

## Open questions

For the user, in the map sitting:

1. **The church only, or any scan?** Recommendation: the church first, and buildings in general only once it has worked.
2. **May pictures of a private scan go to a model provider?** Claude Code sends what the agent looks at to Anthropic. The church is public; another scan may not be.
3. **What is kept as the source of the asset?** The scripts that build it, the Blender file, or both. Recommendation: both, with the scripts leading, because they can be read, compared and run again.
4. **How large may the real-time version be?** Triangles, texture size and target program. It can wait until the cinematic version exists.
