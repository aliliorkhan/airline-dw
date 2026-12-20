# Airline On-Time Data Warehouse — Report Draft

## 1. Introduction and Goals

Commercial air travel generates millions of flight records every year, and flight delays directly affect passengers, airlines, and airport operations. Analyzing long-term on-time performance requires processing more than a decade of historical schedules, departure and arrival delays, cancellations, and delay causes across dozens of carriers and hundreds of airports. Traditional single-file scripts are slow and impractical at this scale.

To address this problem, we built a Hive and Spark data warehouse on HDFS covering US domestic flights from January 2008 to December 2024. The project focuses on three main goals:

1. **Scalable Data Storage:** Store 17 years of cleaned US flight records (100M+ rows) in HDFS partitioned by `year` and `month`, exposed through Hive external and managed tables.
2. **Storage Format Benchmarking:** Compare plain CSV against columnar compressed formats (Parquet with Snappy and ORC with Zlib) across storage footprint, write time, query latency, and partition pruning on both Hive and Spark SQL.
3. **Flight Delay Analytics:** Answer eight analytical questions covering carrier reliability, airport departure delays, seasonal and hourly patterns, delay cause shares, busiest routes, and long-term yearly trends.

The work was organized as a structured multi-day relay pipeline using Git for version control, a July 2019 sample dataset for early script validation, and full-cluster runs once the complete dataset was loaded into HDFS.

---

## 2. Data

### 2.1 Data Source and Scope
The dataset comes from the US Bureau of Transportation Statistics (BTS) *Reporting Carrier On-Time Performance (1987-present)* database. We collected 204 monthly ZIP archives covering January 2008 through December 2024 (~5 GB compressed).

In addition to flight records, two official BTS lookup tables were included for human-readable reporting:
- `L_UNIQUE_CARRIERS`: maps carrier codes to full airline names.
- `L_AIRPORT`: maps airport IATA codes to airport names and locations.

### 2.2 Column Selection and Cleaning Rules
Raw BTS monthly CSV files contain roughly 110 columns (~50 GB uncompressed). To keep storage and cluster memory manageable while retaining all analytical fields, 33 columns were selected (`ingest/clean.py`):

- **Time and date:** `FlightDate`, `DayofMonth`, `DayOfWeek`, `CRSDepTime`, `DepTime`, `DepTimeBlk`, `CRSArrTime`, `ArrTime`
- **Flight identifiers:** `Reporting_Airline`, `Flight_Number_Reporting_Airline`, `Tail_Number`
- **Geography:** `Origin`, `OriginState`, `Dest`, `DestState`
- **Delay and status:** `DepDelay`, `DepDel15`, `ArrDelay`, `ArrDel15`, `Cancelled`, `CancellationCode`, `Diverted`
- **Duration and distance:** `TaxiOut`, `TaxiIn`, `CRSElapsedTime`, `ActualElapsedTime`, `AirTime`, `Distance`
- **Delay causes:** `CarrierDelay`, `WeatherDelay`, `NASDelay`, `SecurityDelay`, `LateAircraftDelay`

The cleaning pipeline applies the following rules:
1. Stream each monthly ZIP archive directly in Python (`latin-1` encoding) without extracting all archives to disk.
2. Drop descriptive text columns such as city names (`"Atlanta, GA"`) whose embedded commas break plain delimiter-based CSV parsing.
3. Strip trailing `.00` from integer-valued numeric fields (e.g., `-5.00` becomes `-5`) so Hive reads them cleanly as `INT` / `SMALLINT` / `TINYINT`, while keeping missing values empty (`serialization.null.format = ''`).
4. Filter out any record missing `FlightDate`, `Origin`, or `Dest`, and log `rows_in`, `rows_out`, and `rows_dropped` to `logs/clean_counts.csv`.
5. Output headerless UTF-8 files partitioned by directory (`year=YYYY/month=M/flights.csv`).

### 2.3 Dataset Volume
- Total monthly files loaded: 204 (`2008-01` to `2024-12`)
- Total flight records: [fill from `logs/clean_counts.csv` after full Day 2 run]
- July 2019 sample size: 659,029 rows (0 dropped)
- January 2008 sample check: 605,765 rows (0 dropped)

---

## 3. Architecture

### 3.1 Software Stack and Environment
The warehouse and analytics pipeline runs on an Ubuntu WSL2 single-node environment with the following software versions:
- **Storage:** Apache Hadoop 3.5.0 (HDFS with replication factor 1)
- **Metastore and SQL Warehouse:** Apache Hive 3.1.3
- **Processing and Analytics:** Apache Spark 3.5.10 (PySpark / Spark SQL with Hive support)
- **Cleaning and Visualization:** Python 3.11, Pandas, Matplotlib

### 3.2 HDFS and Hive Storage Layout
All raw and processed tables are organized under a consistent HDFS hierarchy:
- `/data/airline/raw/flights/year=YYYY/month=M/flights.csv` — external Hive table `airline.flights_csv`
- `/data/airline/lookup/carriers/` — external table `airline.carriers` (TSV)
- `/data/airline/lookup/airports/` — external table `airline.airports` (TSV)
- `/user/hive/warehouse/airline.db/flights_parquet/` — managed partitioned Parquet table
- `/user/hive/warehouse/airline.db/flights_orc/` — managed partitioned ORC table

Partitioning by `(year, month)` splits the 17-year dataset into 204 partitions of roughly 500,000 rows each, balancing partition pruning performance against small-file overhead.

### 3.3 Pipeline Workflow
1. **Ingest:** `ingest/download.sh` retrieves monthly ZIP files; `ingest/clean.py` and `ingest/load.sh` clean, validate, and upload partitions to HDFS.
2. **Warehouse DDL and Validation:** `hive/01_raw.sql` and `hive/04_lookup.sql` register the raw and lookup tables; `hive/data_quality.sql` validates row counts, nulls, extreme values, and duplicate keys.
3. **Columnar Storage and Benchmarking:** `hive/02_parquet.sql` and `hive/03_orc.sql` convert partitions into Parquet and ORC; `benchmark/run_hive.sh` and `benchmark/run_spark.py` measure query execution across five standardized queries.
4. **Delay Analytics and Visualization:** `analysis/run_all.py` executes eight Spark SQL analytical queries and exports CSV summaries; `charts/make_charts.py` renders 300 dpi figures for the final report and presentation.
