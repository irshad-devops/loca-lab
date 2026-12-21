from datetime import datetime

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.providers.postgres.operators.postgres import PostgresOperator


with DAG(
    dag_id="flight_data_pipeline_final",
    start_date=datetime(2026, 1, 1),
    schedule="@daily",
    catchup=False,
    tags=["local", "dataops", "spark", "minio", "postgres"],
) as dag:

    # Task 1: Data quality validation
    validate = BashOperator(
        task_id="validate_data_quality",
        bash_command="python3 /opt/airflow/scripts/validate_flights.py",
    )

    # Task 2: Spark processing and GCC data filtering
    process_data = BashOperator(
        task_id="process_gcc_flight_data",
        bash_command=(
            "/opt/spark/bin/spark-submit "
            "--master spark://spark-master:7077 "
            "--conf spark.executor.memory=1g "
            "--conf spark.driver.memory=1g "
            "--conf spark.sql.shuffle.partitions=2 "
            "--conf spark.jars.ivy=/tmp/.ivy "
            "/opt/airflow/scripts/secure_flight_data.py"
        ),
    )

    # Task 3: Verify processed PostgreSQL records
    audit_check = PostgresOperator(
        task_id="postgresql_record_audit",
        postgres_conn_id="postgres_default",
        sql="SELECT COUNT(*) FROM processed_flight_data;",
    )

    validate >> process_data >> audit_check
