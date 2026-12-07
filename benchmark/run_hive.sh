
#!/bin/bash

set -e
set -o pipefail

output="$1"

if [ -e "$output" ]
then
    echo "Output file already exists"
    exit 1
fi

mkdir -p logs/hive_runs

tables=(
    airline.flights_csv
    airline.flights_parquet
    airline.flights_orc
)

mapfile -t queries < <(awk '
BEGIN {RS=";"}
{
    gsub(/[[:space:]]+/, " ")
    sub(/^ /, "")
    sub(/ $/, "")
    if (length($0)) print
}' benchmark/queries.sql)

echo "engine,table,query,run,seconds" > "$output"

for run in 1 2 3
do
    for qid in "${!queries[@]}"
    do
        for i in 0 1 2
        do
            index=$(( (i + run - 1) % 3 ))
            table="${tables[$index]}"
            query="${queries[$qid]}"
            sql="${query//\{t\}/$table}"
            number=$((qid + 1))

            log="logs/hive_runs/run${run}_B${number}_${table}.log"

            "$HIVE_HOME/bin/beeline" \
                -u jdbc:hive2://127.0.0.1:10000/default \
                -n "$(whoami)" \
                --force=false \
                -e "SET hive.compute.query.using.stats=false; $sql;" \
                > "$log" 2>&1

            seconds=$(grep -E '[0-9]+ rows? selected \([0-9.]+ seconds\)' "$log" |
                tail -n 1 |
                sed -E 's/.*\(([0-9.]+) seconds\).*/\1/')

            if [ -z "$seconds" ]
            then
                echo "Could not read execution time: $log"
                exit 1
            fi

            echo "hive,$table,B$number,$run,$seconds" >> "$output"

            echo "Run $run B$number $table: ${seconds}s"
        done
    done
done

echo "Hive benchmark completed"
