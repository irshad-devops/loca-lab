from pyspark.sql import SparkSession
from pyspark.sql.functions import col

spark = (
    SparkSession.builder
    .appName("Flight Analysis")
    .getOrCreate()
)

try:
    # Read flight dataset
    flight_data = (
        spark.read.format("csv")
        .option("header", "true")
        .option("inferSchema", "true")
        .load("/opt/airflow/dags/data.csv")
    )

    # Repartition
    flight_data_repartition = flight_data.repartition(3)

    print("Flight dataset:")
    flight_data.show()

    # Filter Pakistan destination
    pakistan_destination = flight_data.filter(
        col("DEST_COUNTRY_NAME") == "Pakistan"
    )

    # Filter Pakistan or Singapore origin
    pakistan_singapore_origin = flight_data.filter(
        (col("ORIGIN_COUNTRY_NAME") == "Pakistan") |
        (col("ORIGIN_COUNTRY_NAME") == "Singapore")
    )

    # Group and aggregate
    total_flights = pakistan_singapore_origin.groupBy(
        "DEST_COUNTRY_NAME"
    ).sum("count")

    print("Flights originating from Pakistan or Singapore:")
    total_flights.show()

finally:
    spark.stop()
