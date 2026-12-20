# Airline On-Time Data Warehouse

**ADA University — Introduction to Big Data Analytics**

## Orkhan Alili — Individual Contribution

### 1. Environment Setup

- Configured Ubuntu WSL2.
- Configured Hadoop, Hive, Spark and PySpark.
- Created the project structure and private GitHub repository.

### 2. Data Collection and Preparation

- Downloaded all 204 monthly BTS datasets from January 2008 to December 2024 (approximately 5 GB).
- Developed automated data downloading, cleaning and loading scripts.
- Selected 33 relevant columns for the warehouse.
- Successfully cleaned 1,264,794 flight records from January 2008 and July 2019.

### 3. Data Warehouse Development

- Created the Hive database and partitioned tables.
- Loaded 659,029 sample flight records into HDFS.
- Created and validated CSV, Parquet and ORC tables.
- Created carrier and airport lookup tables.
- Performed data quality checks and validated table relationships.

### 4. Performance Benchmarking

- Developed five benchmark SQL queries.
- Developed automated Hive and Spark benchmarking scripts.
- Successfully completed 90 sample benchmark executions.
- Calculated median query execution times.
- Compared storage sizes and compression ratios.
- Achieved sample storage reductions of 82.31% for Parquet and 83.48% for ORC compared with CSV.

### 5. Flight Delay Analysis

- Developed and tested eight Spark SQL analyses using the July 2019 sample.
- Generated nine analytical CSV result files.
- Validated the analytical results.

### 6. Data Visualization

- Configured Pandas and Matplotlib.
- Developed an automated chart generation script.
- Generated eight sample visualizations.
- Prepared reusable scripts for full-dataset visualization.

### 7. Version Control

- Maintained the GitHub repository.
- Committed and pushed project scripts, sample datasets, benchmark results, analytical results and visualizations.

### Contribution Summary

Developed and successfully tested the main project pipeline using the July 2019 sample, providing a working foundation for the subsequent full-dataset implementation and analysis.
