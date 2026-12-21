import os
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, sha2


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT", "http://minio:9000")

MINIO_ACCESS_KEY = os.getenv(
    "MINIO_ROOT_USER",
    "minioadmin"
)

MINIO_SECRET_KEY = os.getenv(
    "MINIO_ROOT_PASSWORD"
)

INPUT_PATH = "s3a://flight-data/raw/data.csv"

OUTPUT_PATH = "s3a://flight-data/processed/gcc_flights"

DB_URL = "jdbc:postgresql://postgres:5432/flight_analytics"

DB_PROPERTIES = {
    "user": os.getenv("POSTGRES_USER", "airflow"),
    "password": os.getenv("POSTGRES_PASSWORD"),
    "driver": "org.postgresql.Driver"
}


# --------------------------------------------------
# 2. VALIDATE CONFIGURATION
# --------------------------------------------------

if not MINIO_SECRET_KEY:
    raise ValueError("MINIO_ROOT_PASSWORD is not configured.")

if not DB_PROPERTIES["password"]:
    raise ValueError("POSTGRES_PASSWORD is not configured.")


# --------------------------------------------------
# 3. START SPARK SESSION
# --------------------------------------------------

spark = (
    SparkSession.builder
    .appName("Local_DataOps_Secure_Flight_Pipeline")
    .config("spark.executor.instances", "1")
    .config("spark.sql.shuffle.partitions", "2")

    # MinIO / S3A configuration
    .config("spark.hadoop.fs.s3a.endpoint", MINIO_ENDPOINT)
    .config("spark.hadoop.fs.s3a.access.key", MINIO_ACCESS_KEY)
    .config("spark.hadoop.fs.s3a.secret.key", MINIO_SECRET_KEY)
    .config("spark.hadoop.fs.s3a.path.style.access", "true")
    .config("spark.hadoop.fs.s3a.connection.ssl.enabled", "false")
    .config(
        "spark.hadoop.fs.s3a.aws.credentials.provider",
        "org.apache.hadoop.fs.s3a.SimpleAWSCredentialsProvider"
    )
    .config(
        "spark.hadoop.fs.s3a.impl",
        "org.apache.hadoop.fs.s3a.S3AFileSystem"
    )
    .getOrCreate()
)

try:

    # --------------------------------------------------
    # 4. READ RAW DATA FROM MINIO
    # --------------------------------------------------

    print("Reading flight dataset from MinIO...")

    df = spark.read.csv(
        INPUT_PATH,
        header=True,
        inferSchema=True
    )

    print("Dataset loaded successfully.")
    print(f"Total input records: {df.count()}")

    # --------------------------------------------------
    # 5. MASK DESTINATION FIELD
    # --------------------------------------------------

    print("Applying SHA-256 hashing...")

    secure_df = df.withColumn(
        "masked_destination",
        sha2(col("DEST_COUNTRY_NAME"), 256)
    )

    # --------------------------------------------------
    # 6. GCC REGION FILTERING
    # --------------------------------------------------

    gcc_countries = [
        "Saudi Arabia",
        "United Arab Emirates",
        "Qatar",
        "Kuwait",
        "Oman",
        "Bahrain"
    ]

    gcc_df = secure_df.filter(
        col("DEST_COUNTRY_NAME").isin(gcc_countries)
    )

    print(f"GCC records selected: {gcc_df.count()}")

    # --------------------------------------------------
    # 7. SAVE PROCESSED DATA TO MINIO
    # --------------------------------------------------

    print("Saving processed data to MinIO...")

    gcc_df.write \
        .mode("overwrite") \
        .parquet(OUTPUT_PATH)

    print("Processed data saved to MinIO.")

    # --------------------------------------------------
    # 8. SAVE PROCESSED DATA TO POSTGRESQL
    # --------------------------------------------------

    print("Writing processed data to PostgreSQL...")

    gcc_df.write.jdbc(
        url=DB_URL,
        table="processed_flight_data",
        mode="overwrite",
        properties=DB_PROPERTIES
    )

    print("PostgreSQL write completed successfully.")

    print("LOCAL DATAOPS PIPELINE COMPLETED.")

finally:
    spark.stop()
