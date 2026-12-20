# Handoff: Zulfiyya to Nihad (H2)

## Status
Ready for full Parquet and ORC conversion and storage benchmarking.

## What Was Delivered
- External Hive table `airline.flights_csv` registered over `/data/airline/raw/flights` using `hive/01_raw.sql` (`MSCK REPAIR TABLE`).
- Lookup tables `airline.carriers` and `airline.airports` created using `hive/04_lookup.sql`.
- Data quality checks and per-year row counts executed with `hive/data_quality.sql` and saved to `logs/data_quality.md`.
- 2019 full-year trial data loaded into `airline.flights_parquet` using `hive/02_parquet_trial_2019.sql`.

## Verification Summary
- `SHOW PARTITIONS airline.flights_csv`: 204 partitions (fill after run)
- Total rows in `airline.flights_csv`: [fill from `logs/data_quality.md`, must match `logs/clean_counts.csv` and exceed 100,000,000]
- Missing required keys (`flight_date`, `carrier`, `origin`, `dest`): [fill from `logs/data_quality.md`]

## Known Notes
- `flights_parquet` currently holds the 2019 trial partitions; Day 3 will load all 17 years (2008 - 2024) into `flights_parquet` and `flights_orc`.
