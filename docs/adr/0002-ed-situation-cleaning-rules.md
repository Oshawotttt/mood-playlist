# ED situation cleaning rules and their order

EmpatheticDialogues situations include placeholders, repeats with conflicting labels and texts shared across splits, which would leak between train and eval. `clean_ed.py` applies these steps in order:

1. Strip leading and trailing whitespace from `situation`.
2. Drop situations with no ASCII letter `[A-Za-z]`.
3. Drop the lazy situations `C`, `I've got`, `her` (exact match, fixed list in the script). Borderline fragments such as `boy`, `of dying`, `my work` stay.
4. Drop every row of a text that appears in more than one split.
5. One row per repeated text. The winning label is the one used on more copies of the text than any other label; the kept row is the first in file order with that label. If two labels share the top count, every row of the text is dropped.

Cross-split (4) runs before repeats (5): otherwise `My cat died.` (train sad, valid sad) collapses to 1 row and survives in both splits.

## Consequences

- Texts with tied labels are lost rather than guessed.
