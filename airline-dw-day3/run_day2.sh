
#!/bin/bash

set -e
set -o pipefail

hdfs dfs -ls / > /dev/null

bash ingest/load.sh

{
    hdfs dfs -count /data/airline/raw/flights
    hdfs dfs -du -s -h /data/airline/raw/flights
    hdfs dfs -du -h /data/airline/raw/flights/year=2019
    hdfs fsck /data/airline/raw/flights -files -blocks | tail -n 15
} | tee logs/hdfs_checks.txt

python3 -c "
import csv
with open('logs/clean_counts.csv', newline='') as f:
    rows = list(csv.DictReader(f))
print('Months:', len(rows))
print('Total rows:', sum(int(r['rows_out']) for r in rows))
" | tee -a logs/hdfs_checks.txt

"$HIVE_HOME/bin/beeline" \
    -u jdbc:hive2://127.0.0.1:10000/default \
    -n "$(whoami)" \
    -f hive/01_raw.sql

"$HIVE_HOME/bin/beeline" \
    -u jdbc:hive2://127.0.0.1:10000/default \
    -n "$(whoami)" \
    -f hive/04_lookup.sql

"$HIVE_HOME/bin/beeline" \
    -u jdbc:hive2://127.0.0.1:10000/default \
    -n "$(whoami)" \
    -f hive/data_quality.sql | tee logs/data_quality.md

start_ts=$(date +%s)
"$HIVE_HOME/bin/beeline" \
    -u jdbc:hive2://127.0.0.1:10000/default \
    -n "$(whoami)" \
    -f hive/02_parquet_trial_2019.sql
end_ts=$(date +%s)
echo "2019,$((end_ts - start_ts))" > logs/load_parquet_trial_2019.txt

if [ ! -d "results/trial_2019" ]
then
    "${SPARK_HOME:+$SPARK_HOME/bin/}spark-submit" analysis/run_all.py trial flights_parquet
fi

python3 charts/make_charts.py trial

echo "Day 2 finished"
