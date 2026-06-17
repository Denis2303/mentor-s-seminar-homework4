import pandas as pd
from db import wait_db
from s3 import get_client, create_bucket, upload_parquet
from config import TABLES


def get_part_column(df):
    if "date" in df.columns:
        return "date"
    if "timestamp" in df.columns:
        return "timestamp"
    if "failure_date" in df.columns:
        return "failure_date"
    if "start_date" in df.columns:
        return "start_date"
    if "install_date" in df.columns:
        return "install_date"
    return None


def save_table(client, table, df):
    col = get_part_column(df)
    if col is None:
        upload_parquet(client, df, f"raw/{table}/data.parquet")
        return
    temp = df.copy()
    temp["part_date"] = pd.to_datetime(temp[col]).dt.date.astype(str)
    for part_date, part in temp.groupby("part_date"):
        part = part.drop(columns=["part_date"])
        upload_parquet(client, part, f"raw/{table}/date={part_date}/data.parquet")


def main():
    engine = wait_db()
    client = get_client()
    create_bucket(client)
    for table in TABLES:
        df = pd.read_sql(f"select * from {table}", engine)
        save_table(client, table, df)
        print(table, len(df))


if __name__ == "__main__":
    main()
