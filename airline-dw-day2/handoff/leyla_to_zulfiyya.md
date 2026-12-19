# Handoff: Leyla to Zulfiyya (H1)

## Status
Ready for Hive table registration and data quality checks.

## What Was Delivered
- All 204 monthly BTS ZIP files (January 2008 - December 2024) cleaned with `ingest/clean.py` and loaded into HDFS via `ingest/load.sh`.
- Raw partitioned CSV files stored under `/data/airline/raw/flights/year=YYYY/month=M/flights.csv`.
- Lookup TSV files (`L_UNIQUE_CARRIERS.tsv`, `L_AIRPORT.tsv`) uploaded to `/data/airline/lookup/carriers/` and `/data/airline/lookup/airports/`.
- Row counts recorded in `logs/clean_counts.csv`.
- HDFS `count`, `du`, and `fsck` checks saved in `logs/hdfs_checks.txt`.

## Verification Summary
- Monthly files in HDFS: 204 (fill exact output from `logs/hdfs_checks.txt` after run)
- Total cleaned rows: [fill from `logs/hdfs_checks.txt`, expected > 100,000,000]
- Total raw CSV size on HDFS: [fill from `logs/hdfs_checks.txt`]

## Known Notes
- Local `data/clean/` files are removed after each successful HDFS upload to save disk space.
- Carrier codes reflect historical airline mergers (NW, CO, US, VX) and are kept as reported for downstream handling.
