import pandas as pd

FAR_FUTURE = pd.Timestamp("9999-12-31")

def scd6_update(
    src_df: pd.DataFrame,
    dim_df: pd.DataFrame | None,
    natural_key: str,
    type2_cols: list[str],
    type1_cols: list[str],
    start_col: str = "start_date",
    end_col: str = "end_date",
    current_flag: str = "is_current",
    prev_prefix: str = "prev_",
) -> pd.DataFrame:
    
    now = pd.Timestamp.utcnow().floor("s")
    src = src_df.copy()

    if dim_df is None or dim_df.empty:
        out = src.copy()
        out[start_col] = now
        out[end_col] = FAR_FUTURE
        out[current_flag] = 1
        for c in type2_cols:
            out[f"{prev_prefix}{c}"] = pd.NA
        cols = [natural_key] + [c for c in out.columns if c != natural_key]
        return out[cols]

    dim = dim_df.copy()

    for col in [start_col, end_col, current_flag]:
        if col not in dim.columns:
            if col == start_col:
                dim[col] = pd.NaT
            elif col == end_col:
                dim[col] = pd.NaT
            else:
                dim[col] = 0
    for c in type2_cols:
        p = f"{prev_prefix}{c}"
        if p not in dim.columns:
            dim[p] = pd.NA

    current_dim = dim[dim[current_flag] == 1].copy()

    SENTINEL = "__NULL__"
    comp_src = src[[natural_key] + type2_cols].copy()
    comp_cur = current_dim[[natural_key] + type2_cols].copy()
    joined = comp_cur.merge(comp_src, on=natural_key, how="outer", suffixes=("_cur", "_new"))

    existing_keys = set(current_dim[natural_key])
    incoming_keys = set(src[natural_key])
    new_keys = incoming_keys - existing_keys

    
    changed_keys = set()
    for c in type2_cols:
        left = joined[f"{c}_cur"].fillna(SENTINEL)
        right = joined[f"{c}_new"].fillna(SENTINEL)
        mask = left != right
       
        both_present = joined[natural_key].isin(existing_keys & incoming_keys)
        changed_keys |= set(joined.loc[mask & both_present, natural_key])

    unchanged_keys = (existing_keys & incoming_keys) - changed_keys
    missing_in_src_keys = existing_keys - incoming_keys  # delta loads: keep as-is

   
    out = dim.copy()

   
    if changed_keys:
        expire_mask = out[natural_key].isin(changed_keys) & (out[current_flag] == 1)
        out.loc[expire_mask, end_col] = now
        out.loc[expire_mask, current_flag] = 0

    
    rows_to_add = []

    if changed_keys:
       
        add_changed = src[src[natural_key].isin(changed_keys)].copy()
        add_changed[start_col] = now
        add_changed[end_col] = FAR_FUTURE
        add_changed[current_flag] = 1
        
        prev_map = current_dim.set_index(natural_key)  
        for c in type2_cols:
            add_changed[f"{prev_prefix}{c}"] = add_changed[natural_key].map(prev_map[c])
        rows_to_add.append(add_changed)

    if new_keys:
        add_new = src[src[natural_key].isin(new_keys)].copy()
        add_new[start_col] = now
        add_new[end_col] = FAR_FUTURE
        add_new[current_flag] = 1
        for c in type2_cols:
            add_new[f"{prev_prefix}{c}"] = pd.NA
        rows_to_add.append(add_new)

    if rows_to_add:
        to_add = pd.concat(rows_to_add, ignore_index=True)
 
        all_cols = list(set(out.columns) | set(to_add.columns))
        out = out.reindex(columns=all_cols)
        to_add = to_add.reindex(columns=all_cols)
        out = pd.concat([out, to_add], ignore_index=True)

   
    if type1_cols:
        if unchanged_keys:
            mask_curr_unchanged = out[natural_key].isin(unchanged_keys) & (out[current_flag] == 1)
            src_map = src.set_index(natural_key)
            for c in type1_cols:
                if c in src.columns:
                    out.loc[mask_curr_unchanged, c] = out.loc[mask_curr_unchanged, natural_key].map(src_map[c])

    dup_curr = out[out[current_flag] == 1][natural_key].duplicated().any()
    if dup_curr:
        raise ValueError("SCD6 violation: multiple current rows for the same natural key.")

    cols = [natural_key] + [c for c in out.columns if c != natural_key]
    return out[cols]
