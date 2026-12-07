# NYC Taxi Data Pipeline

An Airflow pipeline that loads NYC yellow taxi trips into PostgreSQL, checks the data, and feeds a Metabase dashboard. Everything runs locally with Docker Compose.

```
NYC taxi CSV (monthly) -> Airflow: load -> quality check -> PostgreSQL -> Metabase
```

## What it does

- **Loads in chunks.** Files are read 100,000 rows at a time and written with PostgreSQL `COPY`.
- **Safe to rerun.** Each month is replaced in one transaction, so a rerun never creates duplicates.
- **Removes bad records.** Trips with negative amounts, negative distances, impossible times or the wrong month are dropped.
- **Checks the result.** The run fails if a month is empty, a day is missing, or a pickup zone is blank.

For January 2021 it reads 1,369,765 rows, loads 1,357,437 and rejects 12,328.

## Run it

You need Docker.

```bash
docker compose up -d
```

1. Open Airflow at http://localhost:8081 (login `admin` / `admin`).
2. Turn on the `ingest_yellow_taxi` DAG. It loads January to March 2021.
3. Open Metabase at http://localhost:3000 and add a PostgreSQL database: host `postgres`, port `5432`, database `ny_taxi`, user `taxi`, password `taxi`.
4. Use the queries in [`sql/dashboard_queries.sql`](sql/dashboard_queries.sql) to build the charts.

These logins are for local use only.

An example dashboard is in [this PDF](Metabase%20-%20Ny_taxi_data.pdf).

## Run the tests

```bash
pip install -r requirements.txt
pytest
```

## Project structure

```
dags/ingest_yellow_taxi.py   Airflow DAG: load, then quality check
dags/ingest_data.py          Download, clean, load and check one month
sql/dashboard_queries.sql    Queries behind the charts
tests/test_clean.py          Tests for the cleaning rules
docker-compose.yml           PostgreSQL, Airflow and Metabase
```

## Next steps

- Filter out extreme trip distances, which still raise the average
- Add the taxi zone lookup so charts show zone names
- Move the reporting queries into dbt models
