# mysql_conn.py
import os
from urllib.parse import quote_plus
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
import pandas as pd

load_dotenv()

HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
PORT = int(os.getenv("MYSQL_PORT", "3306"))
USER = os.getenv("MYSQL_USERNAME", "root")
PWD  = os.getenv("MYSQL_PASSWORD", "TEJA@GUNA123s")

# --- Base server connection (no DB specified) ---
SERVER_URL = f"mysql+pymysql://{quote_plus(USER)}:{quote_plus(PWD)}@{HOST}:{PORT}/?charset=utf8mb4"
SERVER_ENGINE = create_engine(SERVER_URL, pool_pre_ping=True, future=True)

def get_engine(db_name: str, create_if_missing: bool = True):
    """
    Return an engine bound to a specific database.
    If create_if_missing=True, the DB will be created if it doesn't exist.
    """
    if create_if_missing:
        with SERVER_ENGINE.connect() as conn:
            conn.execute(
                text(f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
                     "DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            )
            conn.commit()

    URL = f"mysql+pymysql://{quote_plus(USER)}:{quote_plus(PWD)}@{HOST}:{PORT}/{quote_plus(db_name)}?charset=utf8mb4"
    return create_engine(URL, pool_pre_ping=True, future=True)

def read_table(engine, schema: str | None, table: str):
    """Read a full table into a DataFrame using the given engine."""
    ident = f"`{schema}`.`{table}`" if schema else f"`{table}`"
    with engine.connect() as conn:
        return pd.read_sql(text(f"SELECT * FROM {ident}"), conn)

def read_query(engine, sql: str, params: dict | None = None):
    """Run any SQL and return a DataFrame using the given engine."""
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params)

def upload_table(engine, df: pd.DataFrame, schema: str | None, table: str, if_exists: str = "replace"):
    """Upload a DataFrame to a MySQL table in the given engine's database."""
    df.to_sql(
        name=table,
        con=engine,
        schema=schema or None,
        if_exists=if_exists,
        index=False,
        method="multi",
        chunksize=1000,
    )
    print(f"Uploaded DataFrame to {schema + '.' if schema else ''}{table} (rows={len(df)})")
