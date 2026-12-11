from datetime import datetime, timedelta
from airflow.decorators import dag, task
from scripts.extract import extract_market_data
from scripts.transform import transform_market_data
from scripts.load import load_to_warehouse

default_args = {
    "owner": "mab_mab",
    "retries": 2,
    "retry_delay": timedelta(minutes=3),
}


@dag(
    dag_id="gold_market_etl_pipeline",
    default_args=default_args,
    description="Daily ETL for Gold, Silver, and USD Index into PostgreSQL Star Schema",
    schedule="@daily",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["data-engineering", "gold", "warehouse"],
)
def gold_pipeline():

    @task()
    def extract():
        return extract_market_data(period="1y")

    @task()
    def transform(raw_path: str):
        return transform_market_data(raw_path)

    @task()
    def load(clean_path: str):
        load_to_warehouse(clean_path)

    raw_file = extract()
    clean_file = transform(raw_file)
    load(clean_file)


gold_pipeline()