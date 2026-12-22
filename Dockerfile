# ============================================================
# LOCAL DATAOPS PIPELINE
# Apache Airflow 2.7.1 + Spark 3.4.1 + Hadoop S3A
# PostgreSQL JDBC + MinIO + Great Expectations
# ============================================================


# ------------------------------------------------------------
# STAGE 1: DOWNLOAD SPARK AND REQUIRED JARS
# ------------------------------------------------------------

FROM apache/airflow:2.7.1 AS downloader

USER airflow

RUN mkdir -p /tmp/downloads

# Download Apache Spark 3.4.1
RUN curl -fL \
    https://archive.apache.org/dist/spark/spark-3.4.1/spark-3.4.1-bin-hadoop3.tgz \
    -o /tmp/downloads/spark.tgz

# Download Hadoop AWS, AWS SDK and PostgreSQL JDBC
RUN curl -fL \
    https://repo1.maven.org/maven2/org/apache/hadoop/hadoop-aws/3.3.4/hadoop-aws-3.3.4.jar \
    -o /tmp/downloads/hadoop-aws-3.3.4.jar \
    && curl -fL \
    https://repo1.maven.org/maven2/com/amazonaws/aws-java-sdk-bundle/1.12.262/aws-java-sdk-bundle-1.12.262.jar \
    -o /tmp/downloads/aws-java-sdk-bundle-1.12.262.jar \
    && curl -fL \
    https://repo1.maven.org/maven2/org/postgresql/postgresql/42.6.0/postgresql-42.6.0.jar \
    -o /tmp/downloads/postgresql-42.6.0.jar


# ------------------------------------------------------------
# STAGE 2: JAVA 17 RUNTIME
# ------------------------------------------------------------

FROM eclipse-temurin:17-jre-focal AS java-runtime


# ------------------------------------------------------------
# STAGE 3: FINAL AIRFLOW IMAGE
# ------------------------------------------------------------

FROM apache/airflow:2.7.1

USER root

# Install Java 17 runtime
COPY --from=java-runtime /opt/java/openjdk /opt/java/openjdk

# Copy Spark archive
COPY --from=downloader /tmp/downloads/spark.tgz /tmp/spark.tgz

# Extract Spark
RUN mkdir -p /opt/spark \
    && tar -xzf /tmp/spark.tgz -C /opt \
    && mv /opt/spark-3.4.1-bin-hadoop3/* /opt/spark/ \
    && rm -rf /opt/spark-3.4.1-bin-hadoop3 /tmp/spark.tgz

# Install Hadoop S3A dependencies
COPY --from=downloader /tmp/downloads/hadoop-aws-3.3.4.jar /opt/spark/jars/
COPY --from=downloader /tmp/downloads/aws-java-sdk-bundle-1.12.262.jar /opt/spark/jars/

# Install PostgreSQL JDBC driver
COPY --from=downloader /tmp/downloads/postgresql-42.6.0.jar /opt/spark/jars/

# Create directories and configure permissions
RUN mkdir -p /opt/airflow/gx \
    && chown -R airflow: /opt/spark \
    && chown -R airflow: /opt/airflow/gx

# Java and Spark environment
ENV JAVA_HOME=/opt/java/openjdk
ENV SPARK_HOME=/opt/spark
ENV PYTHONPATH="${SPARK_HOME}/python:${SPARK_HOME}/python/lib/py4j-0.10.9.7-src.zip:${PYTHONPATH}"

ENV PATH="${JAVA_HOME}/bin:${SPARK_HOME}/bin:/home/airflow/.local/bin:${PATH}"

ENV PYSPARK_PYTHON=python3
ENV PYSPARK_DRIVER_PYTHON=python3
ENV GX_HOME=/opt/airflow/gx


# ------------------------------------------------------------
# PYTHON DEPENDENCIES
# ------------------------------------------------------------

USER airflow

# Airflow 2.7.1 uses Python 3.8
ARG AIRFLOW_VERSION=2.7.1
ARG AIRFLOW_CONSTRAINTS_URL=https://raw.githubusercontent.com/apache/airflow/constraints-2.7.1/constraints-3.8.txt

# Data processing and PostgreSQL Python libraries
RUN pip install --no-cache-dir \
    --timeout 180 --retries 10 \
    --constraint "${AIRFLOW_CONSTRAINTS_URL}" \
    pandas \
    psycopg2-binary

# Great Expectations
RUN pip install --no-cache-dir \
    --timeout 300 --retries 10 \
    --constraint "${AIRFLOW_CONSTRAINTS_URL}" \
    great_expectations==0.18.22

# Airflow providers
RUN pip install --no-cache-dir \
    --constraint "${AIRFLOW_CONSTRAINTS_URL}" \
    apache-airflow-providers-celery \
    apache-airflow-providers-postgres \
    apache-airflow-providers-hashicorp
