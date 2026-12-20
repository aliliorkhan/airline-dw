# Day 3 columnar storage and benchmark

The included run covers the supplied **July 2019 sample** of 659,029 flights.
It uses DuckDB with PyArrow on local files. Both columnar files match the typed
CSV values row for row across all 33 columns. All five SQL query results matched
across formats during warm-up. **The full January 2008 through December 2024
Hive benchmark still requires the Day 2 warehouse.**

## Handoffs

- **Rahib** receives [the benchmark note](handoff/day3_to_rahib.md), the
  [partition validation](results/partition_validation.csv), and the
  year/month-partitioned [Parquet](samples/day3/flights_parquet) and
  [ORC](samples/day3/flights_orc) sample files.
- **Orkhan** receives [the 45 timed runs](logs/benchmark.csv) and
  [the 15 median results](results/benchmark_summary.csv).
  [Logical file sizes](logs/storage.csv) are recorded in bytes. The CSV size
  is for the uncompressed file used during the benchmark.

The query suite in [benchmark/queries.sql](benchmark/queries.sql) runs a row
count, a carrier average, a July 2019 origin aggregation, a tail-number lookup,
and a monthly carrier/origin aggregation. Each query has three timed runs per
format. Execution order rotates through CSV, Parquet, and ORC. The CSV files
identify the engine and dataset scope. The note ranks formats by the sum of
the five query medians.

## Run on the Day 2 Hive warehouse

With HDFS and HiveServer2 running, and all 204 source months registered in
the non-transactional CSV source table, run from the project root in Ubuntu/WSL.

    bash run_day3.sh

The runner uses the project's default JDBC URL
`jdbc:hive2://127.0.0.1:10000/default` and the current username. Set
`HIVE_JDBC_URL`, `HIVE_USER`, or `BEELINE` for an existing configuration
that uses different settings. The filesystem user needs write access to the
columnar table locations and read access to the CSV source.

The Hive SQL creates missing tables and overwrites the 204 target partitions
from `airline.flights_csv`. New tables use Snappy compression and live under
`/data/airline/columnar`. Existing compatible tables, including the Day 2
Parquet trial table, keep their Hive locations. Run after ingestion finishes
so the CSV partitions stay stable during conversion and benchmarking.

The runner checks the schema, Hive input formats and complete set of monthly
partitions. It compares per-partition row counts and aggregates of full-row
hashes before timing any queries. A successful run updates the five handoff
files above, including the storage CSV, with scope `full_2008_2024`.
Hive run logs are in `logs/day3_hive/`. If a step fails, resolve the
failure and rerun to overwrite the target partitions.

The Hive runner uses Beeline statement timings, including fetching results.
Hive query-result caching and statistics-only query evaluation are disabled.
Filesystem caches are left in their normal state.

## Reproduce the included sample

    python -m pip install duckdb==2.0.1 pyarrow==26.0.1
    python benchmark/run_sample.py

Run these in a separate extracted copy if you need to keep a completed Hive
run's reports. The sample runner decompresses `samples/2019_07.csv.gz`
for the CSV baseline, writes Snappy Parquet and ORC files, checks the typed data,
and updates the same handoff paths with scope `sample_2019_07`. Local timings
include execution and result fetching, with four threads and one warm-up per
query and format.

Hive syntax reference for the conversion and partition checks is in the
[Apache Hive DML guide](https://hive.apache.org/docs/latest/language/languagemanual-dml/)
and [Apache Hive DDL guide](https://hive.apache.org/docs/latest/language/languagemanual-ddl/).
