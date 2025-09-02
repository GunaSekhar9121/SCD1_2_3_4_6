import pandas as pd

def scd4_update(
    src_df: pd.DataFrame,
    curr_df: pd.DataFrame | None,
    hist_df: pd.DataFrame | None,
    natural_key: str,
    tracked_cols: list[str],
    changed_at_col: str = "changed_at",
):
    """
    SCD Type 4 (history table):
    - curr_df: keeps only the latest version (current dimension)
    - hist_df: gets an appended row whenever tracked columns change
    - Works with full or delta snapshots.
    Returns: (curr_out, hist_out)
    """
    now = pd.Timestamp.utcnow().floor("s")

    if curr_df is None or curr_df.empty:
        curr_out = src_df.copy()
        hist_cols = [natural_key] + tracked_cols + [changed_at_col]
        hist_out = pd.DataFrame(columns=hist_cols)
        return curr_out, hist_out

    curr_cols = list(set(curr_df.columns) | set(src_df.columns))
    curr_aligned = curr_df.reindex(columns=curr_cols)
    src_aligned  = src_df.reindex(columns=curr_cols)

    curr_comp = curr_df[[natural_key] + tracked_cols].copy()
    src_comp  = src_df[[natural_key] + tracked_cols].copy()

    joined = curr_comp.merge(src_comp, on=natural_key, how="inner", suffixes=("_curr", "_new"))


    SENTINEL = "__NULL__"
    diffs = []
    for c in tracked_cols:
        left = joined[f"{c}_curr"].fillna(SENTINEL)
        right = joined[f"{c}_new"].fillna(SENTINEL)
        diffs.append(left != right)
    any_changed = diffs[0]
    for d in diffs[1:]:
        any_changed = any_changed | d

    changed_keys = set(joined.loc[any_changed, natural_key])


    if hist_df is None or hist_df.empty:
        hist_cols = [natural_key] + tracked_cols + [changed_at_col]
        hist_out = pd.DataFrame(columns=hist_cols)
    else:
        hist_out = hist_df.copy()
        for col in [natural_key] + tracked_cols + [changed_at_col]:
            if col not in hist_out.columns:
                hist_out[col] = pd.NA

    if changed_keys:
        old_rows = curr_df[curr_df[natural_key].isin(changed_keys)][[natural_key] + tracked_cols].copy()
        old_rows[changed_at_col] = now

        needed_cols = list(set(hist_out.columns) | set(old_rows.columns))
        hist_out = hist_out.reindex(columns=needed_cols)
        old_rows = old_rows.reindex(columns=needed_cols)
        hist_out = pd.concat([hist_out, old_rows], ignore_index=True)


    keep = curr_aligned[~curr_aligned[natural_key].isin(src_aligned[natural_key])]

    curr_out = pd.concat([keep, src_aligned], ignore_index=True)


    cols = [natural_key] + [c for c in curr_out.columns if c != natural_key]
    curr_out = curr_out[cols]

    return curr_out, hist_out
