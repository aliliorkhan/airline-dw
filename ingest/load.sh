
#!/bin/bash

set -e

for year in $(seq 2008 2024)
do
    for month in $(seq 1 12)
    do
        zip="data/zips/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_${year}_${month}.zip"
        folder="/data/airline/raw/flights/year=$year/month=$month"

        if hdfs dfs -test -e "$folder/flights.csv"
        then
            echo "Already uploaded: $year-$month"
            continue
        fi

        if [ ! -f "$zip" ]
        then
            echo "Missing ZIP: $year-$month"
            continue
        fi

        if ! unzip -tq "$zip" > /dev/null
        then
            echo "Incomplete or invalid ZIP: $year-$month"
            continue
        fi

        python3 ingest/clean.py "$year" "$month"

        hdfs dfs -mkdir -p "$folder"

        hdfs dfs -put "data/clean/year=$year/month=$month/flights.csv" "$folder/"

        hdfs dfs -setrep 1 "$folder/flights.csv"

        echo "Uploaded: $year-$month"
    done
done

echo "Loading finished"
