# Day 3 handoff to Rahib

**Parquet was the faster columnar format** (0.2573 s vs 0.3452 s for ORC). Parquet had the lowest total across all three formats. Measured on the July 2019 sample.

Both `airline.flights_parquet` and `airline.flights_orc` use `year` and `month`
partitions. Each format matched `airline.flights_csv` across 659,029 rows
and 1 monthly partition.
DuckDB 2.0.1 with PyArrow 26.0.1 and four threads, reading local files. All 33 source columns in each columnar file matched CSV row for row. The warm-up results of all five SQL queries matched across formats.

Each cell is the median of three runs, in seconds. The total adds the five
query medians and represents one execution of the query suite.

| Query | CSV | Parquet | ORC |
|---|---:|---:|---:|
| B1 | 0.3406 | 0.0083 | 0.0187 |
| B2 | 0.5188 | 0.0471 | 0.0463 |
| B3 | 0.4880 | 0.0533 | 0.0767 |
| B4 | 0.5467 | 0.0546 | 0.1035 |
| B5 | 0.4914 | 0.0940 | 0.1000 |
| Total | 2.3855 | 0.2573 | 0.3452 |

See `results/partition_validation.csv` for validation and
`results/benchmark_summary.csv` for the run times.
