We have tested Last.fm. It's fucking stupid because they deleted a bunch of old shit. MuSe uses it's past data it no longer has. Never mention Last.fm outside the context of MuSe.

<!-- docs-map:start -->
## Docs map

Read a doc only when its row matches the task.

| Doc | Covers | Read when |
|---|---|---|
| `docs/ARCHITECTURE.md` | Goal, model design, catalogue scope, data sources, data layers and scripts, status, milestones, research questions | Touching structure, data layers or adding a script |
| `README.md` | Per-dataset run commands, script arguments and outputs (bronze, silver), EDA setup | Running or changing a data script |
| `docs/adr/` | One decision per file (`NNNN-title.md`), e.g. data-cleaning rules | Before changing past behaviour |
| `tests/fixtures/README.md` | Test fixture sources, what is dummied, how to rebuild | Adding or changing test fixtures |
<!-- docs-map:end -->

## Code comments

Do not add unnecessary comments. Write a comment only when it explains something the code cannot: why a choice was made, a constraint, a workaround, or a non-obvious gotcha. Do not restate what the code does, narrate changes ("added X", "now uses Y"), or leave commented-out code.
