from Connection_sql import get_engine, read_query
from scd6_update import scd6_update
engine = get_engine("Transactions_DB")

src_df = read_query(engine, "SELECT * FROM cleaned_customers")

try:
    dim_df = read_query(engine, "customers_scd6")
    if dim_df.empty:
        dim_df = None
except Exception:
    dim_df = None

updated = scd6_update(
    src_df=src_df,
    dim_df=dim_df,
    natural_key="customer_id",
    type2_cols=["address", "loyalty_status"],   
    type1_cols=["phone_number"],                
)

updated.to_sql("customers_scd6", con=engine, if_exists="replace", index=False)
print("SCD6 done. Rows:", len(updated))
