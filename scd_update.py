import pandas as pd

def scd1_overwrite(src_df: pd.DataFrame,
                   dim_df: pd.DataFrame | None,
                   natural_key: str) -> pd.DataFrame:

    if dim_df is None or dim_df.empty:
        return src_df.copy()

    all_cols = list(set(dim_df.columns) | set(src_df.columns))
    dim_aligned = dim_df.reindex(columns=all_cols)
    src_aligned = src_df.reindex(columns=all_cols)

    dim_without_overwritten = dim_aligned[~dim_aligned[natural_key].isin(src_aligned[natural_key])]

    out = pd.concat([dim_without_overwritten, src_aligned], ignore_index=True)

    cols = [natural_key] + [c for c in out.columns if c != natural_key]
    return out[cols]
