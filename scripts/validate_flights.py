import sys
import pandas as pd
import great_expectations as gx


CSV_PATH = "/opt/airflow/dags/data.csv"


def run_validation():

    print("Starting Flight Data Quality Validation...")

    try:
        # 1. Load dataset
        print(f"Loading dataset: {CSV_PATH}")
        df = pd.read_csv(CSV_PATH)

        # 2. Check required columns
        required_columns = [
            "DEST_COUNTRY_NAME",
            "ORIGIN_COUNTRY_NAME",
            "count",
        ]

        missing_columns = [
            column for column in required_columns
            if column not in df.columns
        ]

        if missing_columns:
            raise ValueError(
                f"Missing required columns: {missing_columns}"
            )

        # 3. Basic dataset checks
        if df.empty:
            raise ValueError("Dataset is empty.")

        # 4. Great Expectations 0.18.22 validation
        print("Running Great Expectations checks...")

        batch = gx.from_pandas(df)

        results = batch.validate(
            expectation_suite=gx.core.ExpectationSuite(
                expectation_suite_name="flight_quality_suite",
                expectations=[
                    gx.core.ExpectationConfiguration(
                        expectation_type="expect_column_values_to_not_be_null",
                        kwargs={
                            "column": "DEST_COUNTRY_NAME",
                        },
                    ),
                    gx.core.ExpectationConfiguration(
                        expectation_type="expect_column_values_to_be_between",
                        kwargs={
                            "column": "count",
                            "min_value": 0,
                        },
                    ),
                    gx.core.ExpectationConfiguration(
                        expectation_type="expect_column_values_to_not_be_null",
                        kwargs={
                            "column": "ORIGIN_COUNTRY_NAME",
                        },
                    ),
                ],
            )
        )

        # 5. Evaluate results
        if results["success"]:
            print("DATA QUALITY GATE PASSED")
            print(f"Rows validated: {len(df)}")
            print("All configured expectations passed.")
            return 0

        print("DATA QUALITY GATE FAILED")
        print(results)
        return 1

    except Exception as error:
        print(f"VALIDATION ERROR: {error}")
        return 1


if __name__ == "__main__":
    sys.exit(run_validation())
