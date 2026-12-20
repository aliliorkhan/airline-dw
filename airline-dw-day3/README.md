
# Airline On-Time Data Warehouse

Big Data Analytics group project at ADA University.

See [Day 3](DAY3.md) for the columnar storage handoff, benchmark results, and
full Hive runner.

The aim of this project is to analyze US flight data
from 2008 to 2024 using Hadoop, Hive and Spark.

## Project Goals

- Store flight data in HDFS.
- Compare CSV, Parquet and ORC formats.
- Analyze flight delays using Spark SQL.
- Visualize analytical results.

## Technologies

- Ubuntu WSL2
- Hadoop 3.5.0
- Hive 3.1.3
- Spark 3.5.10
- Python 3.11
- Pandas
- Matplotlib
- SQL

## Dataset

Source: US Bureau of Transportation Statistics (BTS)

Period: January 2008 - December 2024

- 204 monthly ZIP files downloaded
- Approximately 5 GB of original data
- 33 selected columns
- 659,029 flight records in the July 2019 sample

## Project Structure

- ingest/ - Downloading, cleaning and loading scripts
- hive/ - Hive table creation and validation
- lookup/ - Carrier and airport lookup datasets
- benchmark/ - Performance benchmark scripts
- analysis/ - Spark SQL analytical queries
- results/ - Analytical CSV results
- charts/ - Chart generation script and visualizations
- logs/ - Cleaning statistics and benchmark results
- samples/ - July 2019 sample dataset
- report/ - Report contributions

## Current Progress

- All 204 monthly datasets downloaded.
- July 2019 sample cleaned and loaded into HDFS.
- CSV, Parquet and ORC tables created and validated.
- Carrier and airport lookup tables created.
- 90 sample benchmark executions completed.
- Eight Spark SQL analyses tested.
- Nine sample analytical CSV files generated.
- Eight sample charts generated.

## Data Processing

Download datasets:

    bash ingest/download.sh

Clean an individual month:

    python3 ingest/clean.py 2019 7

Load available datasets into HDFS:

    bash ingest/load.sh

Bulk loading should only be started on the configured
host after checking available storage.

## Sample Results

Storage sizes:

| Format | Size (MB) |
|--------|-----------|
| CSV | 76.24 |
| Parquet | 13.49 |
| ORC | 12.60 |

Sample performance:

- On-time arrival rate: 78.9%
- Late arrival rate: 21.1%
- Average arrival delay: 8.7 minutes
- Cancellation rate: 1.96%

These results represent July 2019 only.

## Data Access

The repository contains the sample dataset, source code,
lookup files, benchmark results and sample charts.

The original monthly ZIP files and HDFS warehouse are
stored on the host computer, not in GitHub.

## Next Steps

- Complete bulk data loading.
- Register all monthly Hive partitions.
- Convert the full dataset into Parquet and ORC.
- Run full-dataset benchmarks.
- Perform partition pruning comparison.
- Generate final analytical results and charts.
- Complete the report and presentation.

