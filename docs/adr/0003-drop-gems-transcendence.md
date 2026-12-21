# Drop GEMS transcendence from the shared mood space

GEMS-9 (Zentner et al. 2008) has nine dimensions. The shared mood space uses eight: transcendence is dropped. The prompt encoder learns only from EmpatheticDialogues situations, labelled through their emotion in `lookup_gems.csv`, and none of ED's 32 emotions maps easily to transcendence. The nearest candidates fit other dimensions better: `impressed` is wonder, and `faithful` describes loyalty to people, which is tenderness. With no ED emotion weighted on transcendence, the column would be 0 for every prompt, so the prompt encoder would never output it and no prompt could match a song on it.

## Consequences

- The space is 8-dimensional (`GEMS_COLS`): wonder, tenderness, nostalgia, peacefulness, power, joyful_activation, tension, sadness.
- MuSe's religious or spiritual seeds (`devotional`, `hymn-like`, `monastic`, `mystical`, `reverent`, `sacred`, `spiritual`) are split across wonder, peacefulness and tenderness. Their `reason` in `lookup_gems.csv` says so.
- The model cannot tell spiritual songs from songs that are only awe-inspiring or calm.
- Results are not directly comparable with work that uses full GEMS-9.
