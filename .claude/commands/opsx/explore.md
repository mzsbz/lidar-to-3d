---
name: "OPSX: Explore"
description: "Explore mode - think through ideas, investigate problems, clarify requirements"
category: Workflow
tags: [workflow, explore]
---

Load OpenSpec's own `openspec-explore` skill and follow it for whatever the user wants to think about.

Two rules on top of it:

- **Exploring is not implementing.** Application code goes through `/opsx:propose`. When the user is ready to start a change, go there rather than creating it from here.
- **File what the exploration turns up.** A real defect or gap that should outlive the conversation goes through `opsx:raise` and, on a `file` verdict, `node scripts/raise-issue.mjs`. Most explorations end with nothing to file.
