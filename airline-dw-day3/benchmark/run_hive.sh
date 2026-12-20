#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C

output="${1:?Usage: bash benchmark/run_hive.sh OUTPUT.csv}"
if [ -e "$output" ]; then
    echo "Output file already exists: $output" >&2
    exit 1
fi

log_dir="${DAY3_HIVE_LOG_DIR:-logs/hive_runs}"
beeline="${BEELINE:-${HIVE_HOME:+$HIVE_HOME/bin/}beeline}"
jdbc_url="${HIVE_JDBC_URL:-jdbc:hive2://127.0.0.1:10000/default}"
hive_user="${HIVE_USER:-$(whoami)}"
mkdir -p "$log_dir" "$(dirname "$output")"

tables=(airline.flights_csv airline.flights_parquet airline.flights_orc)
mapfile -t queries < <(awk '
BEGIN {RS=";"}
{
    gsub(/[[:space:]]+/, " ")
    sub(/^ /, "")
    sub(/ $/, "")
    if (length($0)) print
}' benchmark/queries.sql)
if [ "${#queries[@]}" -ne 5 ]; then
    echo "Expected five benchmark queries" >&2
    exit 1
fi

header="engine,table,query,run,seconds"
if [[ -n "${DAY3_SCOPE:-}" ]]; then
    header="$header,scope"
fi
printf '%s\n' "$header" > "$output"

for run in 1 2 3; do
    for qid in "${!queries[@]}"; do
        for i in 0 1 2; do
            index=$(( (i + run - 1) % 3 ))
            table="${tables[$index]}"
            query="${queries[$qid]}"
            sql="${query//\{t\}/$table}"
            number=$((qid + 1))
            log="$log_dir/run${run}_B${number}_${table}.log"

            if ! "$beeline" -u "$jdbc_url" -n "$hive_user" \
                    --force=false --silent=false --outputformat=tsv2 \
                    --showHeader=false --incremental=true \
                    -e "SET hive.query.results.cache.enabled=false; SET hive.compute.query.using.stats=false; $sql;" \
                    > "$log" 2>&1; then
                echo "Benchmark query failed: $log" >&2
                exit 1
            fi

            seconds=$(sed -nE 's/^([0-9]+ rows? selected|No rows selected) \(([0-9.]+) seconds\).*$/\2/p' "$log" | tail -n 1)
            if [ -z "$seconds" ]; then
                echo "Could not read execution time: $log" >&2
                exit 1
            fi
            row="hive,$table,B$number,$run,$seconds"
            if [[ -n "${DAY3_SCOPE:-}" ]]; then
                row="$row,$DAY3_SCOPE"
            fi
            printf '%s\n' "$row" >> "$output"
            echo "Run $run B$number $table: ${seconds}s"
        done
    done
done
