"""Load one month of NYC yellow taxi trips into PostgreSQL.

The file is read in chunks so it never has to fit in memory. Each month is
replaced in a single transaction, so a rerun cannot create duplicate rows and
a failed run leaves the old data in place.
"""

import argparse
import io
import os

import pandas as pd
import psycopg2

URL = (
    "https://github.com/DataTalksClub/nyc-tlc-data/releases/download/yellow/"
    "yellow_tripdata_{month}.csv.gz"
)

COLUMNS = {
    "tpep_pickup_datetime": "pickup_at",
    "tpep_dropoff_datetime": "dropoff_at",
    "PULocationID": "pickup_zone_id",
    "DOLocationID": "dropoff_zone_id",
    "passenger_count": "passenger_count",
    "trip_distance": "trip_distance",
    "fare_amount": "fare_amount",
    "tip_amount": "tip_amount",
    "total_amount": "total_amount",
}

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS yellow_taxi_trips (
    source_month    text      NOT NULL,
    pickup_at       timestamp NOT NULL,
    dropoff_at      timestamp NOT NULL,
    pickup_zone_id  integer,
    dropoff_zone_id integer,
    passenger_count integer,
    trip_distance   numeric,
    fare_amount     numeric,
    tip_amount      numeric,
    total_amount    numeric
);
CREATE INDEX IF NOT EXISTS idx_trips_month ON yellow_taxi_trips (source_month);
CREATE INDEX IF NOT EXISTS idx_trips_pickup ON yellow_taxi_trips (pickup_at);
"""


def connect():
    return psycopg2.connect(
        host=os.getenv("TAXI_DB_HOST", "localhost"),
        port=os.getenv("TAXI_DB_PORT", "5433"),
        dbname=os.getenv("TAXI_DB_NAME", "ny_taxi"),
        user=os.getenv("TAXI_DB_USER", "taxi"),
        password=os.getenv("TAXI_DB_PASSWORD", "taxi"),
    )


def clean(chunk: pd.DataFrame, month: str) -> pd.DataFrame:
    """Keep the useful columns and drop trips that cannot be real."""
    df = chunk[list(COLUMNS)].rename(columns=COLUMNS)
    df["pickup_at"] = pd.to_datetime(df["pickup_at"])
    df["dropoff_at"] = pd.to_datetime(df["dropoff_at"])
    df["passenger_count"] = df["passenger_count"].astype("Int64")

    valid = (
        (df["pickup_at"].dt.strftime("%Y-%m") == month)
        & (df["dropoff_at"] >= df["pickup_at"])
        & (df["trip_distance"] >= 0)
        & (df["total_amount"] >= 0)
    )
    df = df[valid].copy()
    df.insert(0, "source_month", month)
    return df


def ingest(month: str, source: str | None = None, chunksize: int = 100_000) -> int:
    source = source or URL.format(month=month)
    read = loaded = 0
    conn = connect()
    try:
        with conn, conn.cursor() as cur:
            cur.execute(CREATE_TABLE)
            cur.execute("DELETE FROM yellow_taxi_trips WHERE source_month = %s", (month,))
            for chunk in pd.read_csv(source, chunksize=chunksize, low_memory=False):
                df = clean(chunk, month)
                buffer = io.StringIO()
                df.to_csv(buffer, index=False, header=False)
                buffer.seek(0)
                cur.copy_expert(
                    f"COPY yellow_taxi_trips ({', '.join(df.columns)}) FROM STDIN WITH CSV",
                    buffer,
                )
                read += len(chunk)
                loaded += len(df)
                print(f"read {read:,} rows, loaded {loaded:,}")
    finally:
        conn.close()
    print(f"{month}: loaded {loaded:,} rows, rejected {read - loaded:,}")
    return loaded


def check(month: str) -> None:
    """Fail the run if the loaded month looks wrong."""
    conn = connect()
    try:
        with conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT count(*),
                       count(*) FILTER (WHERE pickup_zone_id IS NULL),
                       count(DISTINCT pickup_at::date)
                FROM yellow_taxi_trips WHERE source_month = %s
                """,
                (month,),
            )
            rows, missing_zone, days = cur.fetchone()
    finally:
        conn.close()
    expected_days = pd.Period(month).days_in_month
    if rows == 0:
        raise ValueError(f"{month}: no rows loaded")
    if missing_zone:
        raise ValueError(f"{month}: {missing_zone} rows have no pickup zone")
    if days != expected_days:
        raise ValueError(f"{month}: found {days} days, expected {expected_days}")
    print(f"{month}: checks passed ({rows:,} rows, {days} days)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--month", default="2021-01", help="YYYY-MM")
    parser.add_argument("--source", help="local file or URL to use instead of the default")
    args = parser.parse_args()
    ingest(args.month, args.source)
    check(args.month)
