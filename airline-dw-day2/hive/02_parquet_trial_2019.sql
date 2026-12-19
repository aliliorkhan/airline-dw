
USE airline;

SET hive.exec.dynamic.partition=true;
SET hive.exec.dynamic.partition.mode=nonstrict;
SET hive.exec.max.dynamic.partitions=1000;
SET hive.exec.max.dynamic.partitions.pernode=1000;

INSERT OVERWRITE TABLE flights_parquet PARTITION (year, month)
SELECT * FROM flights_csv
WHERE year = 2019;
