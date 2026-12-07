
#!/bin/bash

mkdir -p data/zips
cd data/zips || exit 1

for year in $(seq 2008 2024)
do
    for month in $(seq 1 12)
    do
        echo "Downloading $year - $month"

        wget -c "https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_${year}_${month}.zip"

        if [ $? -ne 0 ]
        then
            echo "Download failed: $year - $month"
            exit 1
        fi
    done
done

echo "Downloads completed"
