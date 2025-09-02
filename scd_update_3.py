import pandas as pd

def scd3_update(src_df: pd.DataFrame,
                dim_df: pd.DataFrame | None,
                natural_key: str,
                tracked_cols: list[str],
                prev_prefix: str = "prev_") -> pd.DataFrame:
    """
    SCD Type 3 (limited history, one previous value per tracked column).
    - Keeps current value in each tracked column and a prev_<col> alongside it.
    - No extra rows, no dates.
    """
    # First run → build table with prev_* = NaN
    if dim_df is None or dim_df.empty:
        out = src_df.copy()
        for col in tracked_cols:
            out[f"{prev_prefix}{col}"] = pd.NA
        cols = [natural_key] + [c for c in out.columns if c != natural_key]
        return out[cols]

    # Work on a copy
    out = dim_df.copy()

    # Ensure prev_* columns exist
    for col in tracked_cols:
        pcol = f"{prev_prefix}{col}"
        if pcol not in out.columns:
            out[pcol] = pd.NA

    # Bring incoming values next to current (only key + tracked cols needed)
    incoming = src_df[[natural_key] + tracked_cols].copy()
    merged = out.merge(incoming, on=natural_key, how="left", suffixes=("", "_src"))

    # For each tracked column: if incoming present and different → shift & update
    SENTINEL = "__NULL__"
    for col in tracked_cols:
        pcol = f"{prev_prefix}{col}"
        newcol = f"{col}_src"
        if newcol not in merged.columns:
            continue
        has_new   = merged[newcol].notna()
        changed   = (merged[col].fillna(SENTINEL) != merged[newcol].fillna(SENTINEL)) & has_new
        merged.loc[changed, pcol] = merged.loc[changed, col]          # current → prev
        merged.loc[changed, col]  = merged.loc[changed, newcol]       # incoming → current
        merged = merged.drop(columns=[newcol])

    # Append brand-new keys (present in src, absent in dim) with prev_* = NaN
    new_keys = set(src_df[natural_key]) - set(dim_df[natural_key])
    if new_keys:
        new_rows = src_df[src_df[natural_key].isin(new_keys)].copy()
        for col in tracked_cols:
            new_rows[f"{prev_prefix}{col}"] = pd.NA
        # align columns and append
        all_cols = list(set(merged.columns) | set(new_rows.columns))
        merged = merged.reindex(columns=all_cols)
        new_rows = new_rows.reindex(columns=all_cols)
        merged = pd.concat([merged, new_rows], ignore_index=True)

    # Put key first (optional)
    cols = [natural_key] + [c for c in merged.columns if c != natural_key]
    return merged[cols]
