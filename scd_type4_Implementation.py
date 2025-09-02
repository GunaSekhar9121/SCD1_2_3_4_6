from Connection_sql import get_engine, read_query
from scd_type4_update import scd4_update

engine = get_engine("Transactions_DB")

src_df = read_query(engine, "SELECT * FROM cleaned_customers")

try:
    curr_df = read_query(engine, "scd4_customers_current")
    if curr_df.empty:
        curr_df = None
except Exception:
    curr_df = None

try:
    hist_df = read_query(engine, "scd4_customers_history")
    if hist_df.empty:
        hist_df = None
except Exception:
    hist_df = None

curr_out, hist_out = scd4_update(
    src_df=src_df,
    curr_df=curr_df,
    hist_df=hist_df,
    natural_key="customer_id",
    tracked_cols=["address", "phone_number", "loyalty_status"]
)

curr_out.to_sql("customers_current", con=engine, if_exists="replace", index=False)
hist_out.to_sql("customers_history", con=engine, if_exists="replace", index=False)

print("SCD4 done. Current rows:", len(curr_out), "History rows:", len(hist_out))
