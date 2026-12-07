from datetime import datetime

from airflow.decorators import dag, task


@dag(
    dag_id="ingest_yellow_taxi",
    start_date=datetime(2021, 1, 1),
    end_date=datetime(2021, 3, 1),
    schedule="@monthly",
    catchup=True,
    max_active_runs=1,
    default_args={"retries": 2},
    tags=["ny_taxi"],
)
def ingest_yellow_taxi():
    @task
    def load(data_interval_start=None):
        from ingest_data import ingest

        ingest(data_interval_start.strftime("%Y-%m"))

    @task
    def quality_check(data_interval_start=None):
        from ingest_data import check

        check(data_interval_start.strftime("%Y-%m"))

    load() >> quality_check()


ingest_yellow_taxi()
