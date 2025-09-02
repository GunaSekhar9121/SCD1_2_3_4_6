from Connection_sql import get_engine, read_query
from scd_update_3 import scd3_update

engine = get_engine("Transactions_DB")

src_df = read_query(engine, "SELECT * FROM cleaned_customers")

try:
    dim_df = read_query(engine, "customers_type3")
    if dim_df.empty:
        dim_df = None
except Exception:
    dim_df = None

updated = scd3_update(
    src_df=src_df,
    dim_df=dim_df,
    natural_key="customer_id",
    tracked_cols=["address", "phone_number", "loyalty_status"]  # change as you like
)

updated.to_sql("customers_type3", con=engine, if_exists="replace", index=False)
print("SCD3 done:", len(updated))
